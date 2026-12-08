__all__ = ["handle_message", "parse_command"]

import logging
import re

from django.conf import settings
from django.urls import reverse

import chess.description_quota
import chess.lichess_import
import chess.models
import chess.tasks
import core.ops_status
from telegram_bot.auth import consume_link_code
from telegram_bot.conversation import (
    clear_state,
    get_state,
    set_state,
    STEP_GAME,
    STEP_IMPORT_DESCRIPTION,
    STEP_IMPORT_PUBLISH,
    STEP_IMPORT_TITLE,
    STEP_IMPORT_URL,
    STEP_LINK,
    STEP_RETRY,
    STEP_UNLINK_CONFIRM,
    STEP_UNLINK_TARGET,
)
from telegram_bot.models import TelegramLink
from telegram_bot.permissions import user_is_bot_operator, user_is_bot_owner
from telegram_bot.security import (
    check_inbound_allowed,
    clear_link_failures,
    record_link_failure,
)
from telegram_bot.services import (
    alert_owner_suspicious,
    log_bot_action,
    resolve_linked_user,
    unlink_telegram,
)

logger = logging.getLogger(__name__)

_CMD_RE = re.compile(
    r"^/([a-zA-Z0-9_]+)(?:@(?P<bot>[A-Za-z0-9_]+))?(?:\s+(?P<args>.*))?$",
    re.DOTALL,
)

_PUBLIC_COMMANDS = frozenset({"start", "help", "link", "cancel"})


def parse_command(text: str):
    """Return (command_name_lower, args_str) or (None, "")."""
    raw = (text or "").strip()
    if not raw.startswith("/"):
        return None, ""

    match = _CMD_RE.match(raw)
    if not match:
        return None, ""

    return match.group(1).lower(), (match.group("args") or "").strip()


def handle_message(*, telegram_id: int, username: str, text: str) -> str:
    """
    Dialog-aware handler for private-chat text.

    Multi-step flows for /link, /import, /game, /retry.
    """
    raw = (text or "").strip()
    user = resolve_linked_user(telegram_id=telegram_id)
    is_operator = bool(user and user_is_bot_operator(user))

    blocked = check_inbound_allowed(
        telegram_id=telegram_id,
        text=raw,
        is_linked_operator=is_operator,
    )
    if blocked:
        log_bot_action(
            telegram_id=telegram_id,
            command="security",
            arguments="",
            user=user,
            success=False,
            detail="rate_or_lock",
        )
        return blocked

    command, args = parse_command(raw)

    if command == "cancel":
        clear_state(telegram_id)
        return "Ок, отменяю текущий шаг. Если понадоблюсь — /help."

    if command is not None:
        return _dispatch_command(
            telegram_id=telegram_id,
            username=username,
            user=user,
            is_operator=is_operator,
            command=command,
            args=args,
        )

    state = get_state(telegram_id)
    if state is not None:
        return _continue_dialog(
            telegram_id=telegram_id,
            username=username,
            user=user,
            is_operator=is_operator,
            state=state,
            text=raw,
        )

    if is_operator:
        return (
            "Я жду команду. Напишите /help — покажу, чем могу помочь.\n"
            "Чтобы отменить незавершённый шаг: /cancel"
        )

    return (
        "Привет! Я бот админки сайта.\n"
        "Чтобы подключить доступ, нажмите /link — "
        "я подскажу, что делать дальше.\n"
        "Справка: /help"
    )


# Back-compat alias for older imports / polling.
dispatch_command = handle_message


def _dispatch_command(
    *,
    telegram_id,
    username,
    user,
    is_operator,
    command,
    args,
):
    if command == "start":
        return _cmd_start(is_operator=is_operator)

    if command == "help":
        return _cmd_help(user if is_operator else None)

    if command == "link":
        return _start_link(
            telegram_id=telegram_id,
            username=username,
            args=args,
        )

    if not is_operator:
        log_bot_action(
            telegram_id=telegram_id,
            command=command,
            arguments=args,
            success=False,
            detail="unauthorized",
        )
        alert_owner_suspicious(
            telegram_id=telegram_id,
            kind="unauthorized",
            detail=f"Попытка /{command} без доступа оператора",
        )
        return (
            "Пока у вас нет доступа к операциям.\n"
            "Нажмите /link — пришлю инструкцию по привязке аккаунта."
        )

    if command not in _PUBLIC_COMMANDS and command not in {
        "whoami",
        "status",
        "import",
        "queue",
        "retry",
        "game",
        "unlink",
    }:
        log_bot_action(
            telegram_id=telegram_id,
            command=command,
            arguments=args,
            user=user,
            success=False,
            detail="unknown_command",
        )
        return f"Команду /{command} я не знаю.\n" "Список доступных: /help"

    clear_state(telegram_id)

    starters = {
        "whoami": lambda: _finish(
            telegram_id,
            user,
            "whoami",
            args,
            *_cmd_whoami(user=user),
        ),
        "status": lambda: _finish(
            telegram_id,
            user,
            "status",
            args,
            *_cmd_status(),
        ),
        "queue": lambda: _finish(
            telegram_id,
            user,
            "queue",
            args,
            *_cmd_queue(),
        ),
        "import": lambda: _start_import(telegram_id, user, args),
        "game": lambda: _start_game(telegram_id, user, args),
        "retry": lambda: _retry_or_deny(telegram_id, user, args),
        "unlink": lambda: _unlink_or_deny(telegram_id, user, args),
    }
    handler = starters.get(command)
    if handler is None:
        return "Список доступных команд: /help"

    try:
        return handler()
    except Exception:
        logger.exception(
            "Bot command /%s failed for user=%s",
            command,
            getattr(user, "pk", None),
        )
        log_bot_action(
            telegram_id=telegram_id,
            command=command,
            arguments=args,
            user=user,
            success=False,
            detail="exception",
        )
        return (
            "Что-то пошло не так на моей стороне. "
            "Попробуйте ещё раз чуть позже или напишите владельцу."
        )


def _continue_dialog(
    *,
    telegram_id,
    username,
    user,
    is_operator,
    state,
    text,
):
    step = state.get("step")
    data = state.get("data") or {}

    if step == STEP_LINK:
        return _complete_link(
            telegram_id=telegram_id,
            username=username,
            code=text,
        )

    if not is_operator:
        clear_state(telegram_id)
        return "Сессия шага сброшена: нет доступа.\n" "Начните с /link."

    if step == STEP_IMPORT_URL:
        return _import_got_url(telegram_id, user, text)

    if step == STEP_IMPORT_TITLE:
        return _import_got_title(telegram_id, user, data, text)

    if step == STEP_IMPORT_DESCRIPTION:
        return _import_got_description(telegram_id, user, data, text)

    if step == STEP_IMPORT_PUBLISH:
        return _import_got_publish(telegram_id, user, data, text)

    if step == STEP_GAME:
        return _finish(
            telegram_id,
            user,
            "game",
            text,
            *_cmd_game(token=text),
        )

    if step == STEP_RETRY:
        if not user.is_superuser:
            clear_state(telegram_id)
            log_bot_action(
                telegram_id=telegram_id,
                command="retry",
                arguments=text,
                user=user,
                success=False,
                detail="superuser_only",
            )
            return (
                "Команда /retry доступна только суперпользователю.\n"
                "Обратитесь к владельцу."
            )

        return _finish(
            telegram_id,
            user,
            "retry",
            text,
            *_cmd_retry(token=text),
        )

    if step in {STEP_UNLINK_TARGET, STEP_UNLINK_CONFIRM}:
        if not user.is_superuser:
            clear_state(telegram_id)
            log_bot_action(
                telegram_id=telegram_id,
                command="unlink",
                arguments=text,
                user=user,
                success=False,
                detail="superuser_only",
            )
            return (
                "Команда /unlink доступна только суперпользователю.\n"
                "Обратитесь к владельцу."
            )

        if step == STEP_UNLINK_TARGET:
            return _unlink_got_target(telegram_id, user, text)

        return _unlink_got_confirm(telegram_id, user, data, text)

    clear_state(telegram_id)
    return "Контекст шага сброшен. Начните заново: /help"


def _finish(telegram_id, user, command, arguments, reply, ok, detail):
    clear_state(telegram_id)
    log_bot_action(
        telegram_id=telegram_id,
        command=command,
        arguments=arguments,
        user=user,
        success=ok,
        detail=detail,
    )
    return reply


def _cmd_start(*, is_operator: bool) -> str:
    if is_operator:
        return (
            "Снова на связи. Я помогаю с партиями и очередями на сайте.\n"
            "Команды: /help\n"
            "Отмена текущего шага: /cancel"
        )

    return (
        "Привет! Я бот админки tahero4ek.ru.\n\n"
        "Чтобы получить доступ, нажмите /link — "
        "я пошагово проведу привязку к staff-аккаунту.\n"
        "Справка в любой момент: /help"
    )


def _cmd_help(user) -> str:
    lines = [
        "Вот чем могу помочь:",
        "",
        "/link — привязать Telegram к staff-аккаунту",
        "/whoami — кто вы в системе и какая роль",
        "/status — проверка сервисов (API, БД, очередь…)",
        "/import — импорт с Lichess (описание / черновик)",
        "/queue — очередь AI-описаний",
        "/game — карточка партии по id или slug",
        "/cancel — отменить текущий шаг",
        "/help — эта справка",
    ]
    if user is not None and user.is_superuser:
        lines.insert(
            -2,
            "/retry — failed-описания (только superuser)",
        )
        lines.insert(
            -2,
            "/unlink — отвязать Telegram от staff (только superuser)",
        )

    if user is None:
        lines.insert(
            1,
            "Сейчас доступна только привязка. Остальное — после /link.",
        )
    elif user_is_bot_owner(user):
        lines.append("")
        lines.append("Ваша роль: Owner.")
    else:
        lines.append("")
        lines.append("Ваша роль: Operator.")

    return "\n".join(lines)


def _start_link(*, telegram_id, username, args: str) -> str:
    code = (args or "").split()[0] if args else ""
    if code:
        return _complete_link(
            telegram_id=telegram_id,
            username=username,
            code=code,
        )

    set_state(telegram_id, step=STEP_LINK)
    return (
        "Давайте привяжем аккаунт.\n\n"
        "1) В Django-админке откройте Telegram link codes → Add\n"
        "2) Выберите staff-пользователя и сохраните\n"
        "3) Пришлите мне одноразовый код ответным сообщением\n\n"
        "Код живёт 15 минут. Передумали — /cancel."
    )


def _complete_link(*, telegram_id, username, code: str) -> str:
    user, error = consume_link_code(
        code=code,
        telegram_id=telegram_id,
        telegram_username=username,
    )
    if error:
        locked = record_link_failure(telegram_id)
        log_bot_action(
            telegram_id=telegram_id,
            command="link",
            arguments="",
            success=False,
            detail="link_failed" if not locked else "link_locked",
        )
        clear_state(telegram_id)
        if locked:
            return (
                "Слишком много неверных кодов. "
                "Я временно блокирую привязку (~30 минут) "
                "ради безопасности админки."
            )

        set_state(telegram_id, step=STEP_LINK)
        return f"{error}\n\n" "Пришлите другой код или нажмите /cancel."

    clear_link_failures(telegram_id)
    clear_state(telegram_id)
    log_bot_action(
        telegram_id=telegram_id,
        command="link",
        arguments="",
        user=user,
        success=True,
        detail="linked",
    )
    role = "Owner" if user_is_bot_owner(user) else "Operator"
    return (
        f"Готово! Вы привязаны как {user.get_username()} ({role}).\n"
        f"Ваш Telegram id: {telegram_id}\n\n"
        "Дальше можно /whoami, /status или /import."
    )


_SKIP_TOKENS = frozenset({"-", "пропустить", "skip", "нет"})
_PUBLISH_TOKENS = frozenset(
    {
        "опубликовать",
        "публиковать",
        "publish",
        "да",
        "сейчас",
        "ready",
        "публикация",
    },
)
_DRAFT_TOKENS = frozenset(
    {
        "черновик",
        "draft",
        "нет",
        "-",
        "пропустить",
        "skip",
        "не публиковать",
        "позже",
    },
)


def _is_skip_token(text: str) -> bool:
    return text.strip().lower() in _SKIP_TOKENS


def _parse_publish_choice(text: str) -> bool | None:
    """
    Return True/False for publish/draft, or None if unclear.

    Unclear answers default to draft at the call site (safer for M2).
    """
    normalized = " ".join(text.strip().lower().split())
    if not normalized:
        return False

    if normalized in _PUBLISH_TOKENS:
        return True

    if normalized in _DRAFT_TOKENS:
        return False

    return None


def _prompt_import_description() -> str:
    return (
        "Описание партии — как в форме админки.\n"
        "Напишите текст сами или «-» / «пропустить»: "
        "тогда описание сделает GigaChat.\n"
        "Отмена: /cancel"
    )


def _prompt_import_publish() -> str:
    return (
        "Публиковать сразу или оставить черновик?\n"
        "«опубликовать» — сразу на сайте;\n"
        "«черновик» / «-» / «пропустить» — "
        "ready_to_publish=False (безопаснее по умолчанию).\n"
        "Если ответите непонятно — сохраню как черновик.\n"
        "Отмена: /cancel"
    )


def _start_import(telegram_id, user, args: str):
    if args:
        parts = args.split(None, 1)
        if parts[0].lower() == "lichess":
            rest = parts[1] if len(parts) > 1 else ""
            if not rest:
                set_state(telegram_id, step=STEP_IMPORT_URL)
                return (
                    "Нужна ссылка на партию Lichess.\n"
                    "Пришлите URL следующим сообщением (или /cancel)."
                )

            parts = rest.split(None, 1)

        url = parts[0].strip()
        title = parts[1].strip() if len(parts) > 1 else ""
        if title:
            set_state(
                telegram_id,
                step=STEP_IMPORT_DESCRIPTION,
                data={"url": url, "title": title},
            )
            return (
                "Ссылка и название приняты.\n" + _prompt_import_description()
            )

        set_state(
            telegram_id,
            step=STEP_IMPORT_TITLE,
            data={"url": url},
        )
        return (
            "Ссылка получена. Как назвать партию?\n"
            "Напишите название или «-» / «пропустить», "
            "если оставить авто-название.\n"
            "Отмена: /cancel"
        )

    set_state(telegram_id, step=STEP_IMPORT_URL)
    return (
        "Импорт с Lichess — как в форме админки: ссылка, "
        "название, описание (или GigaChat) и публикация/черновик.\n"
        "Пришлите ссылку на партию "
        "(например https://lichess.org/xxxxxxxx).\n"
        "Отмена: /cancel"
    )


def _import_got_url(telegram_id, user, text: str):
    url = text.strip()
    if not url.startswith("http"):
        set_state(telegram_id, step=STEP_IMPORT_URL)
        return (
            "Похоже, это не ссылка. Пришлите URL, начинающийся с http…\n"
            "Или /cancel."
        )

    set_state(
        telegram_id,
        step=STEP_IMPORT_TITLE,
        data={"url": url},
    )
    return (
        "Отлично. Как назвать партию?\n"
        "Напишите название или «-» / «пропустить».\n"
        "Отмена: /cancel"
    )


def _import_got_title(telegram_id, user, data: dict, text: str):
    url = (data.get("url") or "").strip()
    title = text.strip()
    if _is_skip_token(title):
        title = ""

    set_state(
        telegram_id,
        step=STEP_IMPORT_DESCRIPTION,
        data={"url": url, "title": title},
    )
    return _prompt_import_description()


def _import_got_description(telegram_id, user, data: dict, text: str):
    url = (data.get("url") or "").strip()
    title = (data.get("title") or "").strip()
    description = text.strip()
    if _is_skip_token(description):
        description = ""

    set_state(
        telegram_id,
        step=STEP_IMPORT_PUBLISH,
        data={
            "url": url,
            "title": title,
            "description": description,
        },
    )
    return _prompt_import_publish()


def _import_got_publish(telegram_id, user, data: dict, text: str):
    url = (data.get("url") or "").strip()
    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    choice = _parse_publish_choice(text)
    # Safer default (M2): draft unless the user clearly asks to publish.
    ready_to_publish = True if choice is True else False

    return _finish(
        telegram_id,
        user,
        "import",
        url,
        *_do_import(
            user=user,
            game_url=url,
            title=title,
            description=description,
            ready_to_publish=ready_to_publish,
        ),
    )


def _do_import(
    *,
    user,
    game_url: str,
    title: str,
    description: str = "",
    ready_to_publish: bool = False,
):
    description = (description or "").strip()
    generate_description = not bool(description)
    quota_user_id = None

    if generate_description:
        try:
            chess.description_quota.reserve_ai_description_quota(user)
        except chess.description_quota.AiDescriptionQuotaExceeded as exc:
            return (
                f"Квота AI на сегодня исчерпана: {exc.message}",
                False,
                "quota",
            )

        quota_user_id = user.pk

    try:
        game = chess.lichess_import.import_lichess_game(
            game_url=game_url,
            title=title,
            description=description,
            is_featured=False,
            show_on_home=False,
            generate_description=generate_description,
            ready_to_publish=ready_to_publish,
            quota_user_id=quota_user_id,
        )
    except chess.lichess_import.LichessImportError as exc:
        return f"Импорт не удался: {exc.message}", False, exc.message

    site = (
        getattr(settings, "PUBLIC_SITE_ORIGIN", "") or "https://tahero4ek.ru"
    )
    admin_path = reverse(
        f"admin:{game._meta.app_label}_{game._meta.model_name}_change",
        args=[game.pk],
    )
    publish_label = "да" if game.ready_to_publish else "черновик"
    desc_note = (
        "GigaChat в очереди" if generate_description else "ваше описание"
    )
    lines = [
        f"Партия сохранена: #{game.pk} — {game.title}",
        f"slug: {game.slug}",
        f"lichess: {game.lichess_id or '—'}",
        f"к публикации: {publish_label}",
        f"описание: {desc_note} ({game.description_status})",
        f"админка: {site}{admin_path}",
    ]
    if game.ready_to_publish:
        lines.append(f"на сайте: {site}/chess/games/{game.slug}")

    return "\n".join(lines), True, f"game_id={game.pk}"


def _start_game(telegram_id, user, args: str):
    if args:
        return _finish(
            telegram_id,
            user,
            "game",
            args,
            *_cmd_game(token=args),
        )

    set_state(telegram_id, step=STEP_GAME)
    return (
        "Пришлите id или slug партии следующим сообщением.\n" "Отмена: /cancel"
    )


def _retry_or_deny(telegram_id, user, args: str):
    if not user.is_superuser:
        log_bot_action(
            telegram_id=telegram_id,
            command="retry",
            arguments=args,
            user=user,
            success=False,
            detail="superuser_only",
        )
        return (
            "Команда /retry доступна только суперпользователю.\n"
            "Обратитесь к владельцу."
        )

    return _start_retry(telegram_id, user, args)


def _start_retry(telegram_id, user, args: str):
    if args:
        return _finish(
            telegram_id,
            user,
            "retry",
            args,
            *_cmd_retry(token=args),
        )

    set_state(telegram_id, step=STEP_RETRY)
    return (
        "Что повторить?\n"
        "• id или slug одной партии\n"
        "• или напишите «все» — для failed-описаний (до 20 штук)\n"
        "Отмена: /cancel"
    )


def _cmd_whoami(*, user):
    role = "Owner" if user_is_bot_owner(user) else "Operator"
    link = getattr(user, "telegram_link", None)
    tid = link.telegram_id if link else "?"
    reply = (
        f"Вы: {user.get_username()} (id={user.pk})\n"
        f"Роль: {role}\n"
        f"staff={user.is_staff}, superuser={user.is_superuser}\n"
        f"Telegram id: {tid}"
    )
    return reply, True, "ok"


def _unlink_or_deny(telegram_id, user, args: str):
    if not user.is_superuser:
        log_bot_action(
            telegram_id=telegram_id,
            command="unlink",
            arguments=args,
            user=user,
            success=False,
            detail="superuser_only",
        )
        return (
            "Команда /unlink доступна только суперпользователю.\n"
            "Обратитесь к владельцу."
        )

    token = (args or "").strip()
    if token:
        return _unlink_got_target(telegram_id, user, token)

    set_state(telegram_id, step=STEP_UNLINK_TARGET)
    return (
        "Кого отвязать?\n"
        "• telegram_id (число)\n"
        "• или «я» — отвязать ваш текущий Telegram\n"
        "Отмена: /cancel"
    )


def _unlink_got_target(telegram_id, user, text: str):
    raw = (text or "").strip()
    if raw.lower() in {"я", "me", "self"}:
        target_tid = int(telegram_id)
    elif raw.isdigit() or (raw.startswith("-") and raw[1:].isdigit()):
        target_tid = int(raw)
    else:
        set_state(telegram_id, step=STEP_UNLINK_TARGET)
        return (
            "Нужен числовой telegram_id или «я».\n"
            "Попробуйте ещё раз или /cancel."
        )

    try:
        link = TelegramLink.objects.select_related("user").get(
            telegram_id=target_tid,
        )
    except TelegramLink.DoesNotExist:
        clear_state(telegram_id)
        log_bot_action(
            telegram_id=telegram_id,
            command="unlink",
            arguments=str(target_tid),
            user=user,
            success=False,
            detail="link_not_found",
        )
        return f"Привязки с telegram_id={target_tid} нет."

    set_state(
        telegram_id,
        step=STEP_UNLINK_CONFIRM,
        data={
            "target_tid": target_tid,
            "username": link.user.get_username(),
            "user_id": link.user_id,
        },
    )
    return (
        f"Отвязать {link.user.get_username()} "
        f"(django id={link.user_id}, telegram_id={target_tid})?\n"
        "Ответьте «да» или «нет». Отмена: /cancel"
    )


def _unlink_got_confirm(telegram_id, user, data, text: str):
    answer = (text or "").strip().lower()
    if answer in {"нет", "no", "n"}:
        clear_state(telegram_id)
        return "Ок, никого не отвязываю."

    if answer not in {"да", "yes", "y"}:
        set_state(
            telegram_id,
            step=STEP_UNLINK_CONFIRM,
            data=data,
        )
        return "Нужен ответ «да» или «нет» (или /cancel)."

    target_tid = int(data.get("target_tid") or 0)
    ok, detail, username = unlink_telegram(telegram_id=target_tid)
    return _finish(
        telegram_id,
        user,
        "unlink",
        str(target_tid),
        (
            f"Готово: {username or '?'} отвязан "
            f"(telegram_id={target_tid})."
            if ok
            else f"Не удалось отвязать telegram_id={target_tid} "
            f"({detail})."
        ),
        ok,
        detail,
    )


def _cmd_status():
    snapshot = core.ops_status.collect_bot_ops_status()
    checks = snapshot["checks"]
    lines = ["Проверка сервисов:"]
    bad = snapshot["fail_count"]
    for check in checks:
        mark = "ок" if check.ok else "сбой"
        lines.append(f"• {check.label}: {mark} — {check.detail}")

    summary = (
        f"Итого: {snapshot['ok_count']}/{snapshot['total_count']} в порядке"
    )
    lines.insert(1, summary)
    return "\n".join(lines), bad == 0, summary


def _cmd_queue():
    desc_status = chess.models.SpecialGame.DescriptionStatus
    qs = chess.models.SpecialGame.objects
    pending = qs.filter(description_status=desc_status.PENDING).count()
    running = qs.filter(description_status=desc_status.RUNNING).count()
    failed = qs.filter(description_status=desc_status.FAILED).count()
    recent_failed = list(
        qs.filter(description_status=desc_status.FAILED)
        .order_by("-updated_at")
        .values_list("id", "slug", "description_error")[:5],
    )
    lines = [
        "Очередь AI-описаний:",
        f"ожидают={pending}, в работе={running}, ошибки={failed}",
    ]
    if recent_failed:
        lines.append("Последние ошибки:")
        for gid, slug, err in recent_failed:
            err_s = (err or "")[:80]
            lines.append(f"• #{gid} {slug}: {err_s}")

    return "\n".join(lines), True, f"p={pending},r={running},f={failed}"


def _cmd_retry(*, token: str):
    desc_status = chess.models.SpecialGame.DescriptionStatus
    games = chess.models.SpecialGame.objects.filter(
        description_status=desc_status.FAILED,
    )
    raw = (token or "").strip()
    if raw.lower() in {"все", "all", "*"}:
        raw = ""

    if raw:
        if raw.isdigit():
            games = games.filter(pk=int(raw))
        else:
            games = games.filter(slug=raw)

        if not games.exists():
            return (
                f"Нет failed-партии по «{raw}».",
                False,
                "not_found",
            )

    queued = 0
    skipped = 0
    for game in games[:20]:
        if chess.tasks.schedule_description_generation(game):
            queued += 1
        else:
            skipped += 1

    reply = f"В очередь: {queued}, пропущено: {skipped}."
    return reply, queued > 0 or skipped == 0, reply


def _cmd_game(*, token: str):
    raw = (token or "").strip()
    if not raw:
        return "Нужен id или slug партии.", False, "usage"

    game = None
    if raw.isdigit():
        game = chess.models.SpecialGame.objects.filter(pk=int(raw)).first()

    if game is None:
        game = chess.models.SpecialGame.objects.filter(slug=raw).first()

    if game is None:
        return f"Партия «{raw}» не найдена.", False, "not_found"

    site = (
        getattr(settings, "PUBLIC_SITE_ORIGIN", "") or "https://tahero4ek.ru"
    )
    admin_path = reverse(
        f"admin:{game._meta.app_label}_{game._meta.model_name}_change",
        args=[game.pk],
    )
    lines = [
        f"#{game.pk} {game.title}",
        f"slug: {game.slug}",
        f"соперник: {game.opponent or '—'}",
        f"результат: {game.result or '—'}",
        f"Δ рейтинга: {game.rating_delta}",
        f"к публикации: {game.ready_to_publish}, featured: {game.is_featured}",
        f"описание: {game.description_status}",
    ]
    if game.description_error:
        lines.append(f"ошибка описания: {game.description_error[:120]}")

    lines.append(f"админка: {site}{admin_path}")
    if game.ready_to_publish:
        lines.append(f"на сайте: {site}/chess/games/{game.slug}")

    return "\n".join(lines), True, f"game_id={game.pk}"

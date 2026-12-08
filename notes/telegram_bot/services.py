__all__ = [
    "alert_owner_suspicious",
    "generate_link_code",
    "log_bot_action",
    "owner_telegram_id",
    "resolve_linked_user",
    "resolve_owner_alert_chat_id",
    "send_bot_message",
    "unlink_telegram",
]

from datetime import timedelta
import html
import logging
import secrets
import string

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

import core.telegram_notify
from telegram_bot.models import BotActionLog, TelegramLink, TelegramLinkCode

logger = logging.getLogger(__name__)

_CODE_ALPHABET = string.ascii_uppercase + string.digits
_CODE_LENGTH = 8
_CODE_TTL = timedelta(minutes=15)

# Owner suspicious-activity alerts: one per kind+telegram_id per window.
_ALERT_COOLDOWN_SECONDS = 15 * 60


def generate_link_code(*, user) -> TelegramLinkCode:
    """Create a fresh one-time link code for a staff user (15 minutes)."""
    for _ in range(20):
        code = "".join(
            secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_LENGTH)
        )
        if not TelegramLinkCode.objects.filter(code=code).exists():
            return TelegramLinkCode.objects.create(
                user=user,
                code=code,
                expires_at=timezone.now() + _CODE_TTL,
            )

    raise RuntimeError("Could not allocate a unique Telegram link code")


def resolve_linked_user(*, telegram_id: int):
    """Return active linked Django user or None."""
    try:
        link = TelegramLink.objects.select_related("user").get(
            telegram_id=telegram_id,
            is_active=True,
        )
    except TelegramLink.DoesNotExist:
        return None

    user = link.user
    if not user.is_active:
        return None

    return user


def unlink_telegram(*, telegram_id: int):
    """
    Delete TelegramLink for telegram_id.

    Returns (ok: bool, detail: str, username: str).
    """
    try:
        link = TelegramLink.objects.select_related("user").get(
            telegram_id=telegram_id,
        )
    except TelegramLink.DoesNotExist:
        return False, "link_not_found", ""

    username = link.user.get_username()
    link.delete()
    return True, "unlinked", username


def send_bot_message(*, chat_id: int, text: str) -> bool:
    """Send a DM reply via the shared bot token (not the alert chat)."""
    # Telegram hard limit ~4096; plain text for command replies.
    clipped = text if len(text) <= 3900 else text[:3890] + "…"
    return core.telegram_notify.send_telegram_message(
        clipped,
        chat_id=chat_id,
        parse_mode="",
    )


def log_bot_action(
    *,
    telegram_id: int,
    command: str,
    arguments: str = "",
    user=None,
    success: bool = True,
    detail: str = "",
) -> BotActionLog:
    return BotActionLog.objects.create(
        user=user if user is not None and getattr(user, "pk", None) else None,
        telegram_id=telegram_id,
        command=command[:64],
        arguments=(arguments or "")[:2000],
        success=success,
        detail=(detail or "")[:4000],
    )


def owner_telegram_id() -> int | None:
    raw = getattr(settings, "TELEGRAM_OWNER_ID", None)
    if raw in (None, ""):
        return None

    try:
        return int(raw)
    except (TypeError, ValueError):
        logger.warning("Invalid TELEGRAM_OWNER_ID=%r", raw)
        return None


def resolve_owner_alert_chat_id() -> int | None:
    """
    Prefer Owner DM: TELEGRAM_OWNER_ID, else active
    TelegramLink of a superuser.
    """
    configured = owner_telegram_id()
    if configured is not None:
        return configured

    link = (
        TelegramLink.objects.filter(
            is_active=True,
            user__is_active=True,
            user__is_superuser=True,
        )
        .order_by("linked_at")
        .first()
    )
    if link is None:
        return None

    return int(link.telegram_id)


def alert_owner_suspicious(
    *,
    telegram_id: int,
    kind: str,
    detail: str,
) -> bool:
    """
    Notify Owner about suspicious admin-bot activity (cooldown per kind+id).

    Prefers Owner DM via chat_id; falls back to TELEGRAM_CHAT_ID alert channel.
    Never include secrets, link codes, or PGN in ``detail``.
    """
    kind_key = (kind or "other").strip()[:40] or "other"
    cooldown_key = f"tg_bot:alert:{kind_key}:{telegram_id}"
    if cache.get(cooldown_key):
        return False

    safe_detail = html.escape((detail or "").strip()[:200] or "без деталей")
    message = (
        "<b>Подозрительная активность в admin-боте</b>\n"
        f"<b>telegram_id:</b> <code>{int(telegram_id)}</code>\n"
        f"<b>событие:</b> {html.escape(kind_key)}\n"
        f"<b>детали:</b> {safe_detail}"
    )

    owner_chat = resolve_owner_alert_chat_id()
    if owner_chat is not None:
        sent = core.telegram_notify.send_telegram_message(
            message,
            chat_id=owner_chat,
        )
    else:
        sent = core.telegram_notify.schedule_telegram_message(message)

    if sent:
        cache.set(cooldown_key, True, timeout=_ALERT_COOLDOWN_SECONDS)
        logger.warning(
            "Admin bot suspicious activity alert: kind=%s telegram_id=%s",
            kind_key,
            telegram_id,
        )

    return bool(sent)

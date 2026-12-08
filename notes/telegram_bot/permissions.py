__all__ = [
    "GROUP_OPERATOR",
    "GROUP_OWNER",
    "OPERATOR_VIEW_MODELS",
    "ensure_bot_groups",
    "user_is_bot_operator",
    "user_is_bot_owner",
]

from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from telegram_bot.models import BotActionLog, TelegramLink, TelegramLinkCode

GROUP_OWNER = "Bot Owner"
GROUP_OPERATOR = "Bot Operator"

# Read-only Django admin surface for Bot Operator (view_* only).
OPERATOR_VIEW_MODELS = (
    ("chess", "specialgame"),
    ("chess", "chessriskanalysis"),
    ("chess", "chessrating"),
    ("chess", "chesspuzzle"),
    ("chess", "ratinghistory"),
    ("experience", "experience"),
    ("experience", "experiencedocument"),
    ("experience", "skill"),
    ("telegram_bot", "telegramlink"),
    # botactionlog / telegramlinkcode: superuser-only (see admin).
)


def _view_permissions_for_operator():
    """Collect view_* rows for OPERATOR_VIEW_MODELS (skip missing)."""
    perms = []
    for app_label, model in OPERATOR_VIEW_MODELS:
        try:
            content_type = ContentType.objects.get(
                app_label=app_label,
                model=model,
            )
        except ContentType.DoesNotExist:
            continue

        perm = Permission.objects.filter(
            content_type=content_type,
            codename=f"view_{model}",
        ).first()
        if perm is not None:
            perms.append(perm)

    return perms


def ensure_bot_groups() -> None:
    """Idempotent: Owner/Operator groups + Operator read-only admin views."""
    content_type = ContentType.objects.get_for_model(TelegramLink)
    operate, _ = Permission.objects.get_or_create(
        codename="operate_bot",
        content_type=content_type,
        defaults={"name": "Can use Operator Telegram bot commands"},
    )
    own, _ = Permission.objects.get_or_create(
        codename="own_bot",
        content_type=content_type,
        defaults={"name": "Can use Owner Telegram bot commands"},
    )

    # Touch related models so ContentTypes exist in fresh DBs.
    ContentType.objects.get_for_model(BotActionLog)
    ContentType.objects.get_for_model(TelegramLinkCode)

    view_perms = _view_permissions_for_operator()

    owner_group, _ = Group.objects.get_or_create(name=GROUP_OWNER)
    owner_group.permissions.add(operate, own, *view_perms)

    operator_group, _ = Group.objects.get_or_create(name=GROUP_OPERATOR)
    operator_group.permissions.add(operate, *view_perms)

    # Sensitive audit/secrets: strip from groups (heal). Superuser-only.
    for model, codename in (
        (TelegramLinkCode, "view_telegramlinkcode"),
        (BotActionLog, "view_botactionlog"),
    ):
        ct = ContentType.objects.get_for_model(model)
        perm = Permission.objects.filter(
            content_type=ct,
            codename=codename,
        ).first()
        if perm is not None:
            owner_group.permissions.remove(perm)
            operator_group.permissions.remove(perm)


def user_is_bot_owner(user) -> bool:
    if user is None or not user.is_authenticated:
        return False

    if user.is_superuser:
        return True

    return user.has_perm("telegram_bot.own_bot")


def user_is_bot_operator(user) -> bool:
    if user is None or not user.is_authenticated:
        return False

    if user_is_bot_owner(user):
        return True

    if not user.is_staff:
        return False

    return user.has_perm("telegram_bot.operate_bot")

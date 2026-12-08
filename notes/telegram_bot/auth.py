__all__ = [
    "OwnerIdMisconfigured",
    "consume_link_code",
    "ensure_owner_bootstrap_link",
    "enforce_production_owner_id",
]

import logging

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.db import transaction
from django.utils import timezone

import core.telegram_notify
from telegram_bot.models import TelegramLink, TelegramLinkCode
from telegram_bot.permissions import ensure_bot_groups, GROUP_OWNER
from telegram_bot.services import owner_telegram_id

logger = logging.getLogger(__name__)
User = get_user_model()

_OWNER_ID_ALERT = (
    "⚠️ Admin bot: TELEGRAM_OWNER_ID отсутствует или неверный. "
    "Запуск бота прерван."
)
_BOOTSTRAP_REFUSE_ALERT = (
    "⚠️ Admin bot: Owner bootstrap отклонён — Telegram уже привязан "
    "к пользователю без прав суперпользователя. Повышение не выполнено."
)


class OwnerIdMisconfigured(Exception):
    """TELEGRAM_OWNER_ID missing or not the expected production owner."""


def enforce_production_owner_id() -> None:
    """
    Prod fail-fast: TELEGRAM_OWNER_ID must equal TELEGRAM_EXPECTED_OWNER_ID.

    Skipped when DEBUG (local / polling demos). On failure: alert the
    ops channel, then raise so entrypoint does not start the webhook.
    """
    if getattr(settings, "DEBUG", False):
        return

    expected = int(
        getattr(settings, "TELEGRAM_EXPECTED_OWNER_ID", 0),
    )
    configured = owner_telegram_id()
    if configured == expected:
        return

    try:
        core.telegram_notify.send_telegram_message(_OWNER_ID_ALERT)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to send owner-id misconfig alert")

    raise OwnerIdMisconfigured(
        "TELEGRAM_OWNER_ID must be "
        f"{expected} in production (got {configured!r}).",
    )


def _alert_bootstrap_refused() -> None:
    try:
        core.telegram_notify.send_telegram_message(_BOOTSTRAP_REFUSE_ALERT)
    except Exception:  # noqa: BLE001
        logger.exception("Failed to send owner-bootstrap refuse alert")


@transaction.atomic
def consume_link_code(
    *,
    code: str,
    telegram_id: int,
    telegram_username: str = "",
):
    """
    Bind telegram_id to the staff user who owns the code.

    Returns (user, error_message). On success error_message is "".
    """
    normalized = (code or "").strip().upper()
    if not normalized:
        return None, "Код пустой. Использование: /link КОД"

    try:
        link_code = (
            TelegramLinkCode.objects.select_for_update()
            .select_related("user")
            .get(code=normalized)
        )
    except TelegramLinkCode.DoesNotExist:
        return None, "Код не найден или уже использован."

    if not link_code.is_valid:
        return (
            None,
            "Код истёк или уже использован. Запросите новый в админке.",
        )

    user = link_code.user
    if not user.is_active or not user.is_staff:
        return None, "Пользователь кода неактивен или не staff."

    # One Telegram account → one Django user
    existing = TelegramLink.objects.filter(telegram_id=telegram_id).first()
    if existing and existing.user_id != user.pk:
        return None, "Этот Telegram уже привязан к другому аккаунту."

    # One Django user → one Telegram (rebind allowed for same user)
    TelegramLink.objects.update_or_create(
        user=user,
        defaults={
            "telegram_id": telegram_id,
            "telegram_username": (telegram_username or "")[:255],
            "is_active": True,
        },
    )
    link_code.used_at = timezone.now()
    link_code.save(update_fields=["used_at"])
    return user, ""


@transaction.atomic
def ensure_owner_bootstrap_link() -> TelegramLink | None:
    """
    If TELEGRAM_OWNER_ID is set, ensure a superuser link exists for bootstrap.

    Does not create users — only links the first active superuser when no link
    for that telegram_id exists yet.

    Never elevates an existing non-superuser link to Bot Owner (H1).

    Call from manage.py / container startup / local polling — not from the
    webhook request path (avoids env-driven privilege amp on every update).
    """
    tid = owner_telegram_id()
    if tid is None:
        return None

    ensure_bot_groups()
    existing = (
        TelegramLink.objects.filter(telegram_id=tid)
        .select_related("user")
        .first()
    )
    if existing:
        linked = existing.user
        if not linked.is_active or not linked.is_superuser:
            logger.error(
                "Owner bootstrap refused: telegram_id linked to "
                "non-superuser user_id=%s (no Owner elevation)",
                linked.pk,
            )
            _alert_bootstrap_refused()
            return None

        if existing.user.groups.filter(name=GROUP_OWNER).exists() is False:
            group = Group.objects.get(name=GROUP_OWNER)
            existing.user.groups.add(group)

        return existing

    owner = (
        User.objects.filter(is_superuser=True, is_active=True)
        .order_by("pk")
        .first()
    )
    if owner is None:
        logger.warning(
            "TELEGRAM_OWNER_ID set but no active superuser to link",
        )
        return None

    if TelegramLink.objects.filter(user=owner).exists():
        # Superuser already linked to another telegram — do not overwrite
        logger.warning(
            "Owner bootstrap skipped: superuser %s already has "
            "a Telegram link",
            owner.pk,
        )
        return None

    link = TelegramLink.objects.create(
        user=owner,
        telegram_id=tid,
        telegram_username="",
        is_active=True,
    )
    group = Group.objects.get(name=GROUP_OWNER)
    owner.groups.add(group)
    logger.info(
        "Bootstrapped TelegramOwner link telegram_id=%s user=%s",
        link.telegram_id,
        link.user_id,
    )
    return link

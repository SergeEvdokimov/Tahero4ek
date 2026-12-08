__all__ = [
    "MAX_INBOUND_TEXT",
    "check_inbound_allowed",
    "clear_link_failures",
    "record_link_failure",
    "secure_secret_equal",
    "webhook_ip_limited",
]

import hashlib
import hmac

from django.core.cache import cache

import core.rate_limit

# Soft cap: URLs + titles fit; blocks huge paste bombs.
MAX_INBOUND_TEXT = 1500

_MSG_LIMIT = 25
_MSG_WINDOW = 60
_UNLINKED_LIMIT = 12
_UNLINKED_WINDOW = 60
_LINK_FAIL_LIMIT = 5
_LINK_LOCK_SECONDS = 30 * 60
_LINK_FAIL_ALERT_AT = 3
_WEBHOOK_IP_LIMIT = 60
_WEBHOOK_IP_WINDOW = 60


def check_inbound_allowed(
    *,
    telegram_id: int,
    text: str,
    is_linked_operator: bool,
) -> str | None:
    """
    Return a user-facing block reason, or None if the message may proceed.
    """
    from telegram_bot.services import alert_owner_suspicious

    if len(text or "") > MAX_INBOUND_TEXT:
        return (
            "Сообщение слишком длинное. "
            "Сократите текст или пришлите короче."
        )

    lock_key = f"tg_bot:lock:{telegram_id}"
    if cache.get(lock_key):
        alert_owner_suspicious(
            telegram_id=telegram_id,
            kind="lockout",
            detail="Повторное обращение при активной блокировке",
        )
        return (
            "Слишком много неудачных попыток. "
            "Подождите около 30 минут и попробуйте снова."
        )

    msg_key = f"tg_bot:rl:msg:{telegram_id}"
    if (
        core.rate_limit.increment_counter(msg_key, window_seconds=_MSG_WINDOW)
        > _MSG_LIMIT
    ):
        alert_owner_suspicious(
            telegram_id=telegram_id,
            kind="rate_limit",
            detail="Превышен лимит сообщений в минуту",
        )
        return "Слишком много сообщений подряд. Подождите минуту."

    if not is_linked_operator:
        un_key = f"tg_bot:rl:unlinked:{telegram_id}"
        if (
            core.rate_limit.increment_counter(
                un_key,
                window_seconds=_UNLINKED_WINDOW,
            )
            > _UNLINKED_LIMIT
        ):
            alert_owner_suspicious(
                telegram_id=telegram_id,
                kind="rate_limit",
                detail="Лимит запросов для неподтверждённого аккаунта",
            )
            return (
                "Лимит запросов для неподтверждённого аккаунта. "
                "Подождите минуту или завершите /link."
            )

    return None


def record_link_failure(telegram_id: int) -> bool:
    """
    Count a failed /link attempt.

    Returns True if the account is now locked out.
    """
    from telegram_bot.services import alert_owner_suspicious

    fail_key = f"tg_bot:link_fail:{telegram_id}"
    count = core.rate_limit.increment_counter(
        fail_key,
        window_seconds=_LINK_LOCK_SECONDS,
    )
    if count == _LINK_FAIL_ALERT_AT:
        alert_owner_suspicious(
            telegram_id=telegram_id,
            kind="link_fail",
            detail=f"Повторные неверные /link (попыток: {count})",
        )

    if count >= _LINK_FAIL_LIMIT:
        cache.set(
            f"tg_bot:lock:{telegram_id}",
            True,
            timeout=_LINK_LOCK_SECONDS,
        )
        alert_owner_suspicious(
            telegram_id=telegram_id,
            kind="link_lock",
            detail="Блокировка после неверных /link (~30 мин)",
        )
        return True

    return False


def clear_link_failures(telegram_id: int):
    cache.delete(f"tg_bot:link_fail:{telegram_id}")
    cache.delete(f"tg_bot:lock:{telegram_id}")


def webhook_ip_limited(request) -> bool:
    """True when the webhook caller IP should be rejected."""
    return core.rate_limit.rate_limit_exceeded(
        request,
        scope="telegram_webhook",
        limit=_WEBHOOK_IP_LIMIT,
        window_seconds=_WEBHOOK_IP_WINDOW,
    )


def secure_secret_equal(got: str, expected: str) -> bool:
    """
    Constant-time equality for webhook secrets of any length.

    ``secrets.compare_digest`` raises on length mismatch (HTTP 500 oracle).
    Compare SHA-256 digests so the digest length is always equal.
    """
    if not expected:
        return False

    left = hashlib.sha256((got or "").encode("utf-8")).digest()
    right = hashlib.sha256(expected.encode("utf-8")).digest()
    return hmac.compare_digest(left, right)


def digest_secret_hint(value: str) -> str:
    """Short non-reversible hint for logs (never log raw secrets/codes)."""
    raw = (value or "").encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:10]

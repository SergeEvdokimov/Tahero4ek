__all__ = [
    "AI_HOUR_LIMIT",
    "AI_DAY_LIMIT",
    "AiDescriptionQuotaExceeded",
    "reserve_ai_description_quota",
    "notify_ai_description_enqueued",
    "notify_ai_description_failed",
]

import html
import logging

from django.conf import settings
from django.core.cache import cache
from django.utils import timezone

import core.auth_utils
import core.telegram_notify

logger = logging.getLogger(__name__)

AI_HOUR_LIMIT = 10
AI_DAY_LIMIT = 25
_HOUR_TTL = 60 * 60
_DAY_TTL = 60 * 60 * 24


class AiDescriptionQuotaExceeded(Exception):
    def __init__(self, message, *, status_code=429):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _hour_key(user_id, now):
    return f"ai_desc:hour:{user_id}:{now.strftime('%Y%m%d%H')}"


def _day_key(user_id, now):
    return f"ai_desc:day:{user_id}:{now.strftime('%Y%m%d')}"


def _incr_with_ttl(key, ttl):
    if cache.add(key, 1, ttl):
        return 1

    try:
        return cache.incr(key)
    except ValueError:
        cache.set(key, 1, ttl)
        return 1


def reserve_ai_description_quota(user):
    """
    Atomically reserve one AI-generation slot for the user.

    Raises AiDescriptionQuotaExceeded when hour (10) or day (25) limit hit.
    """
    user_id = getattr(user, "pk", None) or 0
    now = timezone.now()
    hour_key = _hour_key(user_id, now)
    day_key = _day_key(user_id, now)

    hour_count = _incr_with_ttl(hour_key, _HOUR_TTL)
    if hour_count > AI_HOUR_LIMIT:
        raise AiDescriptionQuotaExceeded(
            f"Лимит AI-описаний: не больше {AI_HOUR_LIMIT} в час.",
        )

    day_count = _incr_with_ttl(day_key, _DAY_TTL)
    if day_count > AI_DAY_LIMIT:
        raise AiDescriptionQuotaExceeded(
            f"Лимит AI-описаний: не больше {AI_DAY_LIMIT} в сутки.",
        )

    return {"hour": hour_count, "day": day_count}


def notify_ai_description_enqueued(request, game, *, quotas=None):
    user = getattr(request, "user", None)
    username = getattr(user, "username", "?")
    client_ip = core.auth_utils.get_request_client_ip(request)
    quotas = quotas or {}
    hour_used = quotas.get("hour", "?")
    day_used = quotas.get("day", "?")
    message = (
        "<b>AI описание партии</b>\n"
        f"<b>Пользователь:</b> {username}\n"
        f"<b>IP:</b> <code>{client_ip}</code>\n"
        f"<b>Игра:</b> #{game.pk} {game.lichess_id or game.slug}\n"
        f"<b>Модель:</b> {getattr(settings, 'GIGACHAT_MODEL', 'GigaChat')}\n"
        f"<b>Квота (израсходовано):</b> "
        f"час {hour_used}/{AI_HOUR_LIMIT}, "
        f"сутки {day_used}/{AI_DAY_LIMIT}"
    )
    logger.info(
        "AI description enqueued: user=%s game=%s hour=%s day=%s",
        username,
        game.pk,
        hour_used,
        day_used,
    )
    core.telegram_notify.schedule_telegram_message(message)


def notify_ai_description_failed(game, message):
    """Telegram when GigaChat (or the queue) cannot produce a description."""
    game_label = html.escape(str(game.lichess_id or game.slug or game.pk))
    error_text = html.escape((message or "неизвестная ошибка")[:300])
    body = (
        "<b>GigaChat: описание не сгенерировалось</b>\n"
        f"<b>Игра:</b> #{game.pk} {game_label}\n"
        f"<b>Ошибка:</b> {error_text}"
    )
    logger.warning(
        "AI description failed: game=%s error=%s",
        game.pk,
        message,
    )
    core.telegram_notify.schedule_telegram_message(body)

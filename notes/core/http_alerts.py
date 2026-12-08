__all__ = ["observe_response"]

from datetime import timedelta
from functools import lru_cache
import logging
import time

from django.conf import settings
from django.db import DatabaseError, transaction
from django.utils import timezone

from core.models import HttpFailureWindow, TelegramAlert

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _active_operations(time_slot):
    # One read per worker per 30 seconds, shared across all healthy routes.
    return frozenset(
        HttpFailureWindow.objects.filter(announced=True).values_list(
            "operation",
            flat=True,
        ),
    )


def _record_recovery(operation):
    with transaction.atomic():
        removed, _ = HttpFailureWindow.objects.filter(
            operation=operation,
            announced=True,
        ).delete()
        if removed:
            TelegramAlert.objects.create(
                text=f"Notes: {operation} снова отвечает успешно.",
                parse_mode="",
            )
            transaction.on_commit(_active_operations.cache_clear)


@transaction.atomic
def _observe_failure(operation, request_id):
    now = timezone.now()
    window, _ = HttpFailureWindow.objects.select_for_update().get_or_create(
        operation=operation,
    )
    if window.announced:
        return

    if now - window.started_at > timedelta(minutes=5):
        window.started_at = now
        window.failures = 0

    window.failures += 1
    if window.failures >= 3:
        TelegramAlert.objects.create(
            request_id=request_id,
            text=f"Notes: {operation} вернула три ошибки 5xx за пять минут.",
            parse_mode="",
        )
        window.announced = True
        transaction.on_commit(_active_operations.cache_clear)

    window.save()


def observe_response(request, status):
    if not settings.TELEGRAM_QUEUE_ALERTS or settings.DEBUG:
        return

    match = getattr(request, "resolver_match", None)
    if not match or request.method not in {
        "GET",
        "POST",
        "PUT",
        "PATCH",
        "DELETE",
        "HEAD",
    }:
        return

    # Only the developer-defined route template enters storage / Telegram.
    operation = f"{request.method} {match.route}"[:250]
    try:
        if status >= 500:
            _observe_failure(operation, request.request_id)
        elif 200 <= status < 300:
            if operation in _active_operations(int(time.monotonic() // 30)):
                _record_recovery(operation)
    except DatabaseError:
        # A broken DB cannot persist alerts. Django still logs the original
        # HTTP failure, and observability must never break the response.
        if status < 500:
            logger.debug("Delivery state unavailable")

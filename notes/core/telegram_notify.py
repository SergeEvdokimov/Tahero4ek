__all__ = ["schedule_telegram_message", "send_telegram_message"]

import json
import logging
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import django.conf
import django.core.signals
from django.db import DatabaseError, transaction

from core.logging_events import current_request_id

logger = logging.getLogger(__name__)

# Connect timeout only; unreachable Telegram still costs a few seconds.
TELEGRAM_HTTP_TIMEOUT_SECONDS = 2
_request_depth = threading.local()


def _bump_request_depth(sender, **kwargs):
    _request_depth.n = getattr(_request_depth, "n", 0) + 1


def _drop_request_depth(sender, **kwargs):
    _request_depth.n = max(getattr(_request_depth, "n", 0) - 1, 0)


django.core.signals.request_started.connect(
    _bump_request_depth,
    dispatch_uid="telegram-request-depth-start",
)
django.core.signals.request_finished.connect(
    _drop_request_depth,
    dispatch_uid="telegram-request-depth-finish",
)


def _in_http_request():
    return getattr(_request_depth, "n", 0) > 0


def _alerts_enabled() -> bool:
    """Prod/ops only: never spam Telegram from local DEBUG runserver."""
    settings = django.conf.settings
    token = getattr(settings, "TELEGRAM_BOT_TOKEN", "") or ""
    chat_id = getattr(settings, "TELEGRAM_CHAT_ID", "") or ""
    if not token or not chat_id:
        return False

    # Local `runserver` / DEBUG. Tests keep DEBUG=True but set RUNNING_TESTS.
    if getattr(settings, "DEBUG", False) and not getattr(
        settings,
        "RUNNING_TESTS",
        False,
    ):
        return False

    return True


def send_telegram_message(text, *, parse_mode="HTML", chat_id=None):
    """
    Send via the shared Telegram bot token.

    Alerts (no chat_id): require TELEGRAM_CHAT_ID and prod/ops enablement.
    Bot replies (explicit chat_id): require only TELEGRAM_BOT_TOKEN so the
    admin bot can DM operators independently of the alert channel.
    """
    token = getattr(django.conf.settings, "TELEGRAM_BOT_TOKEN", "") or ""
    if not token:
        return False

    if chat_id is None:
        if not _alerts_enabled():
            return False

        target_chat = django.conf.settings.TELEGRAM_CHAT_ID
    else:
        # Local DEBUG still skips alert-channel spam; explicit DM chat_id
        # is used by the admin bot and must work in tests / ops containers.
        if (
            getattr(django.conf.settings, "DEBUG", False)
            and not getattr(django.conf.settings, "RUNNING_TESTS", False)
            and not getattr(
                django.conf.settings,
                "TELEGRAM_BOT_ALLOW_DEBUG",
                False,
            )
        ):
            return False

        target_chat = chat_id

    fields = {
        "chat_id": target_chat,
        "text": text,
        "disable_web_page_preview": "true",
    }
    if parse_mode:
        fields["parse_mode"] = parse_mode

    payload = urllib.parse.urlencode(fields).encode("utf-8")
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=payload,
        method="POST",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=TELEGRAM_HTTP_TIMEOUT_SECONDS,
        ) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (
        urllib.error.URLError,
        TimeoutError,
        json.JSONDecodeError,
    ):
        return False

    if not body.get("ok"):
        return False

    return True


def _spawn_send(text, parse_mode):
    threading.Thread(
        target=send_telegram_message,
        kwargs={"text": text, "parse_mode": parse_mode},
        daemon=True,
        name="telegram-notify",
    ).start()


def schedule_telegram_message(text, *, parse_mode="HTML"):
    """
    Send Telegram without blocking an HTTP response.

    During a request, wait for ``request_finished`` so 2FA is not delayed
    by api.telegram.org. Celery and management commands have no request
    cycle, so send immediately.
    """
    if django.conf.settings.TELEGRAM_QUEUE_ALERTS:
        if django.conf.settings.DEBUG:
            return False

        from core.models import TelegramAlert
        from core.tasks import deliver_telegram_alert

        try:
            alert = TelegramAlert.objects.create(
                text=text,
                parse_mode=parse_mode,
                request_id=current_request_id.get(),
            )
            transaction.on_commit(
                lambda: deliver_telegram_alert.apply_async(
                    args=(alert.pk,),
                    retry=False,
                ),
                robust=True,
            )
        except DatabaseError:
            logger.exception(
                "Could not persist a Telegram alert",
                extra={"event": "telegram.enqueue_failed"},
            )
            return False

        return True

    if not _alerts_enabled():
        return False

    if not _in_http_request():
        return send_telegram_message(text, parse_mode=parse_mode)

    dispatch_uid = f"tg-{time.time_ns()}-{threading.get_ident()}"

    def _on_finished(sender, **kwargs):
        django.core.signals.request_finished.disconnect(
            _on_finished,
            dispatch_uid=dispatch_uid,
        )
        _spawn_send(text, parse_mode)

    django.core.signals.request_finished.connect(
        _on_finished,
        dispatch_uid=dispatch_uid,
        weak=False,
    )
    return True

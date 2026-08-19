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


def send_telegram_message(text, *, parse_mode="HTML"):
    """Send via deploy/CI Telegram bot. No-op if secrets are unset."""
    token = django.conf.settings.TELEGRAM_BOT_TOKEN
    chat_id = django.conf.settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
        return False

    payload = urllib.parse.urlencode(
        {
            "chat_id": chat_id,
            "text": text,
            "parse_mode": parse_mode,
            "disable_web_page_preview": "true",
        },
    ).encode("utf-8")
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
    ) as error:
        logger.warning("Telegram notification failed: %s", error)
        return False

    if not body.get("ok"):
        logger.warning("Telegram API error: %s", body)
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
    token = django.conf.settings.TELEGRAM_BOT_TOKEN
    chat_id = django.conf.settings.TELEGRAM_CHAT_ID
    if not token or not chat_id:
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

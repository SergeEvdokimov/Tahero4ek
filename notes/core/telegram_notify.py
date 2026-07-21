__all__ = ["send_telegram_message"]

import json
import logging
import urllib.error
import urllib.parse
import urllib.request

import django.conf

logger = logging.getLogger(__name__)


def send_telegram_message(text, *, parse_mode="HTML"):
    """Send a message via the deploy/CI Telegram bot. No-op if secrets are unset."""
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
        with urllib.request.urlopen(request, timeout=10) as response:
            body = json.loads(response.read().decode("utf-8"))
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as error:
        logger.warning("Telegram notification failed: %s", error)
        return False

    if not body.get("ok"):
        logger.warning("Telegram API error: %s", body)
        return False

    return True

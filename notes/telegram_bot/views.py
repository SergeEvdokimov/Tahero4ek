__all__ = ["TelegramWebhookView"]

import json

from django.conf import settings
from django.http import HttpResponse, HttpResponseForbidden, JsonResponse
from django.utils.decorators import method_decorator
from django.views import View
from django.views.decorators.csrf import csrf_exempt

from telegram_bot.commands import handle_message
from telegram_bot.security import secure_secret_equal, webhook_ip_limited
from telegram_bot.services import send_bot_message


def _configured_webhook_secret() -> str:
    return (getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or "").strip()


def _configured_header_secret() -> str:
    return (
        getattr(settings, "TELEGRAM_WEBHOOK_HEADER_SECRET", "") or ""
    ).strip()


@method_decorator(csrf_exempt, name="dispatch")
class TelegramWebhookView(View):
    """
    Telegram Bot API webhook.

    URL path secret + mandatory X-Telegram-Bot-Api-Secret-Token header.
    Private chats only; groups/channels ignored.
    """

    http_method_names = ["post", "head", "options"]

    def post(self, request, webhook_secret: str):
        expected = _configured_webhook_secret()
        if not secure_secret_equal(webhook_secret, expected):
            return HttpResponseForbidden("forbidden")

        # M-1: header secret is mandatory before any body processing.
        header_secret = _configured_header_secret()
        got = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if not secure_secret_equal(got, header_secret):
            return HttpResponseForbidden("forbidden")

        if webhook_ip_limited(request):
            return JsonResponse({"ok": False, "error": "rate"}, status=429)

        if len(request.body) > 64_000:
            return JsonResponse(
                {"ok": False, "error": "too_large"},
                status=413,
            )

        try:
            payload = json.loads(request.body.decode("utf-8") or "{}")
        except (UnicodeDecodeError, json.JSONDecodeError):
            return JsonResponse({"ok": False, "error": "bad_json"}, status=400)

        # Owner bootstrap is NOT per-request (audit M-5): only
        # `ensure_telegram_bot_groups` / bot entrypoint / polling startup.

        message = payload.get("message") or payload.get("edited_message")
        if not isinstance(message, dict):
            # Callback queries / other updates: ack, ignore for MVP.
            return JsonResponse({"ok": True})

        chat = message.get("chat") or {}
        if chat.get("type") != "private":
            return JsonResponse({"ok": True})

        text = message.get("text") or ""
        if not text:
            return JsonResponse({"ok": True})

        from_user = message.get("from") or {}
        try:
            telegram_id = int(from_user.get("id"))
        except (TypeError, ValueError):
            return JsonResponse({"ok": True})

        username = (from_user.get("username") or "")[:255]
        chat_id = chat.get("id")
        try:
            chat_id = int(chat_id)
        except (TypeError, ValueError):
            return JsonResponse({"ok": True})

        reply = handle_message(
            telegram_id=telegram_id,
            username=username,
            text=text,
        )
        if reply:
            send_bot_message(chat_id=chat_id, text=reply)

        return JsonResponse({"ok": True})

    def head(self, request, webhook_secret: str):
        expected = _configured_webhook_secret()
        if not secure_secret_equal(webhook_secret, expected):
            return HttpResponseForbidden("forbidden")

        return HttpResponse(status=200)

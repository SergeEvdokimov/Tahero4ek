__all__ = ["Command"]

import json
import time
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from telegram_bot.auth import ensure_owner_bootstrap_link
from telegram_bot.commands import handle_message
from telegram_bot.permissions import ensure_bot_groups
from telegram_bot.services import send_bot_message


class Command(BaseCommand):
    help = (  # noqa: A003
        "Local/dev long-polling for the admin bot (no public webhook). "
        "Deletes any webhook on this token while running."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--timeout",
            type=int,
            default=25,
            help="Telegram long-poll timeout seconds (default 25).",
        )

    def handle(self, *args, **options):
        token = (getattr(settings, "TELEGRAM_BOT_TOKEN", "") or "").strip()
        if not token:
            raise CommandError("TELEGRAM_BOT_TOKEN is empty")

        if not (
            settings.DEBUG
            or getattr(settings, "TELEGRAM_BOT_ALLOW_DEBUG", False)
            or getattr(settings, "RUNNING_TESTS", False)
        ):
            raise CommandError(
                "Refusing polling outside DEBUG / TELEGRAM_BOT_ALLOW_DEBUG "
                "(use webhook in production).",
            )

        ensure_bot_groups()
        link = ensure_owner_bootstrap_link()
        if link is not None:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Owner linked: telegram_id={link.telegram_id} "
                    f"user={link.user_id}",
                ),
            )
        else:
            self.stdout.write(
                "Owner bootstrap skipped — set TELEGRAM_OWNER_ID "
                "or /link a code from admin.",
            )

        self._api(token, "deleteWebhook", {"drop_pending_updates": "false"})
        self.stdout.write(
            self.style.WARNING(
                "Webhook deleted for this token. "
                "Ctrl+C to stop. Chat the bot in Telegram DMs.",
            ),
        )

        offset = None
        timeout = max(1, int(options["timeout"]))
        try:
            while True:
                params = {
                    "timeout": str(timeout),
                    "allowed_updates": json.dumps(
                        ["message", "edited_message"],
                    ),
                }
                if offset is not None:
                    params["offset"] = str(offset)

                try:
                    body = self._api(
                        token,
                        "getUpdates",
                        params,
                        http_timeout=timeout + 35,
                    )
                except CommandError as exc:
                    self.stderr.write(str(exc))
                    time.sleep(2)
                    continue

                for update in body.get("result") or []:
                    update_id = update.get("update_id")
                    if isinstance(update_id, int):
                        offset = update_id + 1

                    try:
                        self._handle_update(update)
                    except Exception as exc:  # noqa: BLE001
                        self.stderr.write(f"update handler error: {exc}")
                        continue
        except KeyboardInterrupt:
            self.stdout.write("\nPolling stopped.")

    def _handle_update(self, update):
        message = update.get("message") or update.get("edited_message")
        if not isinstance(message, dict):
            return

        chat = message.get("chat") or {}
        if chat.get("type") != "private":
            return

        text = message.get("text") or ""
        if not text:
            return

        from_user = message.get("from") or {}
        try:
            telegram_id = int(from_user.get("id"))
            chat_id = int(chat.get("id"))
        except (TypeError, ValueError):
            return

        username = (from_user.get("username") or "")[:255]
        reply = handle_message(
            telegram_id=telegram_id,
            username=username,
            text=text,
        )
        preview = (reply or "").replace("\n", " | ")[:120]
        # ASCII only: Windows consoles often use cp1251 and choke on arrows.
        self.stdout.write(f"IN  {telegram_id} {text!r}")
        self.stdout.write(f"OUT {preview}")
        if reply:
            send_bot_message(chat_id=chat_id, text=reply)

    def _api(self, token, method, payload, *, http_timeout=60):
        data = urllib.parse.urlencode(payload).encode("utf-8")
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{token}/{method}",
            data=data,
            method="POST",
        )
        try:
            with urllib.request.urlopen(
                request,
                timeout=http_timeout,
            ) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as exc:
            raise CommandError(f"Telegram {method} failed: {exc}") from exc

        if not body.get("ok"):
            raise CommandError(f"Telegram {method} error: {body}")

        return body

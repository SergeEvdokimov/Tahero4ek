__all__ = ["Command"]

import json
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = (  # noqa: A003
        "Register Telegram webhook URL "
        "(https://PUBLIC_SITE_ORIGIN/telegram/webhook/<secret>/)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--delete",
            action="store_true",
            help="Delete webhook instead of setting it.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Print URL only, do not call Telegram API.",
        )

    def handle(self, *args, **options):
        token = (getattr(settings, "TELEGRAM_BOT_TOKEN", "") or "").strip()
        if not token:
            raise CommandError("TELEGRAM_BOT_TOKEN is empty")

        if options["delete"]:
            api = f"https://api.telegram.org/bot{token}/deleteWebhook"
            payload = {"drop_pending_updates": "false"}
            if options["dry_run"]:
                self.stdout.write("DRY-RUN deleteWebhook")
                return

            self._post(api, payload)
            self.stdout.write(self.style.SUCCESS("Webhook deleted."))
            return

        secret = (
            getattr(settings, "TELEGRAM_WEBHOOK_SECRET", "") or ""
        ).strip()
        if not secret:
            raise CommandError("TELEGRAM_WEBHOOK_SECRET is empty")

        header_secret = (
            getattr(settings, "TELEGRAM_WEBHOOK_HEADER_SECRET", "") or ""
        ).strip()
        if not header_secret:
            raise CommandError(
                "TELEGRAM_WEBHOOK_HEADER_SECRET is empty "
                "(required for setWebhook secret_token)",
            )

        origin = (
            getattr(settings, "PUBLIC_SITE_ORIGIN", "")
            or "https://tahero4ek.ru"
        ).rstrip("/")
        url = f"{origin}/telegram/webhook/{secret}/"
        payload = {
            "url": url,
            "allowed_updates": json.dumps(["message", "edited_message"]),
            "drop_pending_updates": "false",
            "secret_token": header_secret,
        }

        if options["dry_run"]:
            self.stdout.write(
                f"DRY-RUN setWebhook url={url} secret_token=<set>",
            )
            return

        api = f"https://api.telegram.org/bot{token}/setWebhook"
        body = self._post(api, payload)
        self.stdout.write(self.style.SUCCESS(f"Webhook set: {url}"))
        self.stdout.write(json.dumps(body, ensure_ascii=False, indent=2))

    def _post(self, api_url, payload):
        data = urllib.parse.urlencode(payload).encode("utf-8")
        request = urllib.request.Request(api_url, data=data, method="POST")
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                body = json.loads(response.read().decode("utf-8"))
        except (
            urllib.error.URLError,
            TimeoutError,
            json.JSONDecodeError,
        ) as exc:
            raise CommandError(
                f"Telegram API call failed: {exc}",
            ) from exc

        if not body.get("ok"):
            raise CommandError(f"Telegram API error: {body}")

        return body

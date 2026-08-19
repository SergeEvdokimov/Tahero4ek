__all__ = []

from django.core.management.base import BaseCommand

import core.telegram_notify


class Command(BaseCommand):
    help = (  # noqa: A003
        "Send one Telegram ops alert (no-op if bot secrets unset)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "message",
            help="Plain or HTML text (parse_mode=HTML by default).",
        )

    def handle(self, *args, **options):
        message = (options["message"] or "").strip()
        if not message:
            self.stderr.write("Empty message")
            raise SystemExit(2)

        if core.telegram_notify.send_telegram_message(message):
            self.stdout.write("sent")
            return

        self.stderr.write("Telegram send failed or not configured")
        raise SystemExit(1)

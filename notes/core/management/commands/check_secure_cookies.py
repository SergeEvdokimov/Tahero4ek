__all__ = []

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand

import core.ops_alerts
import core.telegram_notify

CACHE_KEY_ALERT = "ops:secure_cookies_alert_sent"
DEFAULT_COOLDOWN_MINUTES = core.ops_alerts.OPS_COOLDOWN_MINUTES


class Command(BaseCommand):
    help = (  # noqa: A003
        "Fail (and Telegram) when production session/CSRF cookies lack Secure."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--cooldown-minutes",
            type=int,
            default=DEFAULT_COOLDOWN_MINUTES,
            help="Min minutes between repeated Telegram alerts.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Do not send Telegram; still exit non-zero if insecure.",
        )

    def handle(self, *args, **options):
        cooldown = max(int(options["cooldown_minutes"]), 1) * 60
        dry_run = bool(options["dry_run"])

        if settings.DEBUG:
            self.stdout.write("ok: skipped (DEBUG)")
            return

        session_ok = bool(settings.SESSION_COOKIE_SECURE)
        csrf_ok = bool(settings.CSRF_COOKIE_SECURE)
        if session_ok and csrf_ok:
            cache.delete(CACHE_KEY_ALERT)
            self.stdout.write("ok: SESSION+CSRF Secure")
            return

        detail = (
            f"SESSION_COOKIE_SECURE={session_ok} "
            f"CSRF_COOKIE_SECURE={csrf_ok}"
        )
        self.stderr.write(f"insecure cookies: {detail}")
        if dry_run:
            raise SystemExit(1)

        if cache.get(CACHE_KEY_ALERT):
            self.stdout.write("alert suppressed by cooldown")
            raise SystemExit(1)

        sent = core.telegram_notify.send_telegram_message(
            "<b>Secure cookies OFF</b>\n"
            f"{detail}.\n"
            "Remove bootstrap False lines from <code>.env</code>, "
            "set <code>DJANGO_ENFORCE_SECURE_COOKIES=True</code>, "
            "recreate <code>web</code>.",
        )
        if sent:
            cache.set(CACHE_KEY_ALERT, "1", timeout=cooldown)
            self.stdout.write("alert sent")
        else:
            self.stderr.write("alert not sent (Telegram not configured?)")

        raise SystemExit(1)

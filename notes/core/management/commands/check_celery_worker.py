__all__ = []

from django.core.cache import cache
from django.core.management.base import BaseCommand

import core.ops_alerts
import core.telegram_notify
from notes.celery import app as celery_app

CACHE_KEY_ALERT = "ops:celery_worker_alert_sent"
CACHE_KEY_FAILS = "ops:celery_worker_fail_count"
DEFAULT_COOLDOWN_MINUTES = core.ops_alerts.OPS_COOLDOWN_MINUTES
DEFAULT_TIMEOUT_SECONDS = 5.0
DEFAULT_FAIL_THRESHOLD = core.ops_alerts.CELERY_FAIL_THRESHOLD
# Keep fail streak across cron ticks (every 10 min) for a few hours.
FAIL_COUNT_TTL_SECONDS = 6 * 60 * 60


class Command(BaseCommand):
    help = (  # noqa: A003
        "Ping Celery workers via the broker. Exit 0 if at least one replies; "
        "otherwise count consecutive misses and Telegram after threshold "
        "(rate-limited), then exit 1."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--timeout",
            type=float,
            default=DEFAULT_TIMEOUT_SECONDS,
            help="Celery inspect ping timeout in seconds.",
        )
        parser.add_argument(
            "--fail-threshold",
            type=int,
            default=DEFAULT_FAIL_THRESHOLD,
            help="Consecutive failed pings before Telegram alert.",
        )
        parser.add_argument(
            "--cooldown-minutes",
            type=int,
            default=DEFAULT_COOLDOWN_MINUTES,
            help="Min minutes between repeated Telegram alerts.",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="Do not send Telegram; still exit non-zero if down.",
        )

    def handle(self, *args, **options):
        timeout = max(float(options["timeout"]), 0.5)
        threshold = max(int(options["fail_threshold"]), 1)
        cooldown = max(int(options["cooldown_minutes"]), 1) * 60
        dry_run = bool(options["dry_run"])

        try:
            replies = celery_app.control.inspect(timeout=timeout).ping() or {}
        except Exception as error:  # noqa: BLE001 — surface any broker failure
            replies = {}
            self.stderr.write(f"inspect error: {error}")

        if replies:
            cache.delete(CACHE_KEY_ALERT)
            cache.delete(CACHE_KEY_FAILS)
            names = ", ".join(sorted(replies.keys()))
            self.stdout.write(f"ok: {names}")
            return

        fails = int(cache.get(CACHE_KEY_FAILS) or 0) + 1
        cache.set(CACHE_KEY_FAILS, fails, timeout=FAIL_COUNT_TTL_SECONDS)
        self.stderr.write(
            f"Celery worker not responding to ping " f"({fails}/{threshold})",
        )

        if dry_run:
            raise SystemExit(1)

        if not core.ops_alerts.celery_should_notify(
            fails,
            threshold=threshold,
        ):
            self.stdout.write(
                f"down (waiting for {threshold} consecutive fails)",
            )
            raise SystemExit(1)

        if cache.get(CACHE_KEY_ALERT):
            self.stdout.write("down (alert suppressed by cooldown)")
            raise SystemExit(1)

        sent = core.telegram_notify.send_telegram_message(
            "<b>Celery worker DOWN</b>\n"
            f"Inspect ping failed {fails}x in a row "
            f"(timeout={timeout:.0f}s). "
            "Check <code>docker compose ps worker</code> on the VPS.",
        )
        if sent:
            cache.set(CACHE_KEY_ALERT, "1", timeout=cooldown)
            self.stdout.write("alert sent")
        else:
            self.stderr.write("alert not sent (Telegram not configured?)")

        raise SystemExit(1)

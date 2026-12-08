__all__ = []

import os
from pathlib import Path

from django.conf import settings
from django.core.cache import cache
from django.core.management.base import BaseCommand

import core.nginx_tls
import core.ops_alerts
import core.telegram_notify

CACHE_KEY_ALERT = "ops:https_redirect_alert_sent"
DEFAULT_COOLDOWN_MINUTES = core.ops_alerts.OPS_COOLDOWN_MINUTES


class Command(BaseCommand):
    help = (  # noqa: A003
        "Fail when production SSL redirect drifts from nginx-only ownership "
        "(SECURE_SSL_REDIRECT must stay False; optional nginx conf check)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--conf",
            default="",
            help=(
                "Path to nginx TLS conf (runtime.conf / ssl.conf.template). "
                "When omitted, uses NGINX_TLS_CONF if set."
            ),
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
            help="Do not send Telegram; still exit non-zero on failure.",
        )

    def handle(self, *args, **options):
        cooldown = max(int(options["cooldown_minutes"]), 1) * 60
        dry_run = bool(options["dry_run"])
        conf_path = (options.get("conf") or "").strip() or os.environ.get(
            "NGINX_TLS_CONF",
            "",
        ).strip()

        if settings.DEBUG:
            self.stdout.write("ok: skipped (DEBUG)")
            return

        problems = []
        if settings.SECURE_SSL_REDIRECT:
            problems.append(
                "SECURE_SSL_REDIRECT=True "
                "(must be False; nginx owns HTTP->HTTPS, Next SSR uses "
                "http://web:8000)",
            )

        if conf_path:
            path = Path(conf_path)
            if not path.is_file():
                problems.append(f"nginx conf not found: {path}")
            else:
                text = path.read_text(encoding="utf-8")
                if core.nginx_tls.conf_is_tls_mode(text):
                    errors = core.nginx_tls.validate_tls_https_redirect_conf(
                        text,
                    )
                    if errors:
                        problems.append(
                            core.nginx_tls.format_tls_redirect_errors(errors),
                        )
                else:
                    self.stdout.write(f"ok: conf not in TLS mode yet ({path})")

        if not problems:
            cache.delete(CACHE_KEY_ALERT)
            self.stdout.write(
                "ok: SECURE_SSL_REDIRECT=False (nginx owns HTTP->HTTPS)",
            )
            return

        detail = "; ".join(problems)
        self.stderr.write(f"https redirect check failed: {detail}")
        if dry_run:
            raise SystemExit(1)

        if cache.get(CACHE_KEY_ALERT):
            self.stdout.write("alert suppressed by cooldown")
            raise SystemExit(1)

        sent = core.telegram_notify.send_telegram_message(
            "<b>HTTPS redirect check failed</b>\n"
            f"{detail}.\n"
            "Keep <code>DJANGO_SECURE_SSL_REDIRECT=False</code>; "
            "restore <code>docker/nginx/runtime.conf</code> from "
            "<code>ssl.conf.template</code> "
            "(listen 80 default_server -> return 301 https).",
        )
        if sent:
            cache.set(CACHE_KEY_ALERT, "1", timeout=cooldown)
            self.stdout.write("alert sent")
        else:
            self.stderr.write("alert not sent (Telegram not configured?)")

        raise SystemExit(1)

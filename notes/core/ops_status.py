"""Collect green/red ops checks for the staff dashboard."""

__all__ = [
    "BOT_STATUS_CHECK_KEYS",
    "CHECK_META",
    "CheckResult",
    "collect_bot_ops_status",
    "collect_ops_status",
    "incident_for_check",
    "sanitize_bot_status_detail",
]

from dataclasses import asdict, dataclass
from datetime import timedelta
from pathlib import Path
import re
import shutil
import socket
import time

from django.conf import settings
from django.db import connection
from django.utils import timezone
from kombu import Connection

import core.ops_alerts
from notes.celery import app as celery_app

try:
    from django_celery_results.models import TaskResult
except ImportError:  # pragma: no cover
    TaskResult = None

_CRED_IN_URL = re.compile(r"(://[^:/@]*:)([^@/]+)(@)")

# Absolute / home-ish paths that must not leak into Telegram /status.
_ABS_PATH = re.compile(
    r"(?:[A-Za-z]:\\(?:[^\s,)\]]+)?"
    r"|/(?:var|app|opt|home|tmp|usr|etc|mnt|data|root)"
    r"(?:/[^\s,)\]]*)?)",
)

# Bot /status: no host paths, cookie or TLS check noise.
BOT_STATUS_CHECK_KEYS = frozenset(
    {
        "api",
        "database",
        "broker",
        "celery",
        "celery_failures",
    },
)


def _safe_detail(text, *, limit=200):
    """Trim and scrub credentials that exception strings may embed."""
    cleaned = _CRED_IN_URL.sub(r"\1***\3", str(text))
    return cleaned[:limit]


def sanitize_bot_status_detail(text, *, limit=160) -> str:
    """Strip credentials and filesystem paths from bot-facing status text."""
    cleaned = _safe_detail(text, limit=limit * 2)
    cleaned = _ABS_PATH.sub("[path]", cleaned)
    return cleaned[:limit]


def collect_bot_ops_status(*, celery_timeout=3.0):
    """
    Narrow ops snapshot for Telegram /status.

    Excludes disk/backup (paths), secure_cookies, https_redirect.
    Details are path-sanitized.
    """
    full = collect_ops_status(celery_timeout=celery_timeout)
    checks = [
        CheckResult(
            key=item.key,
            label=item.label,
            ok=item.ok,
            detail=sanitize_bot_status_detail(item.detail),
        )
        for item in full["checks"]
        if item.key in BOT_STATUS_CHECK_KEYS
    ]
    overall_ok = all(item.ok for item in checks) if checks else True
    ok_count = sum(1 for item in checks if item.ok)
    total = len(checks)
    return {
        "ok": overall_ok,
        "checks": checks,
        "ok_count": ok_count,
        "total_count": total,
        "fail_count": total - ok_count,
    }


# icon key + human impact / next steps for the incident panel
CHECK_META = {
    "api": {
        "icon": "code",
        "impact": "Публичный API / health могут быть недоступны.",
        "next_steps": [
            "Проверить gunicorn / контейнер web",
            "Смотреть логи web за последние минуты",
            "curl /api/health/ с хоста",
        ],
    },
    "database": {
        "icon": "database",
        "impact": "Чтение и запись данных остановлены.",
        "next_steps": [
            "docker compose ps db",
            "Проверить POSTGRE_* в .env",
            "Смотреть логи Postgres",
        ],
    },
    "broker": {
        "icon": "broker",
        "impact": ("Очередь задач недоступна; Celery не сможет брать работу."),
        "next_steps": [
            "docker compose ps redis",
            "Проверить CELERY_BROKER_URL / REDIS_PASSWORD",
            "Перезапустить redis",
        ],
    },
    "celery": {
        "icon": "worker",
        "impact": (
            "Фоновые задачи не обрабатываются (описания партий и т.п.)."
        ),
        "next_steps": [
            "docker compose ps worker",
            "docker compose logs worker --tail 100",
            "Перезапустить worker",
        ],
    },
    "disk": {
        "icon": "disk",
        "impact": (
            "Риск падения сервисов и сбоя бэкапов из‑за нехватки места."
        ),
        "next_steps": [
            "df -h /",
            "Почистить Docker / логи / старые дампы",
            "Проверить media и backups",
        ],
    },
    "backup": {
        "icon": "backup",
        "impact": ("Нет свежего дампа — восстановление после аварии сложнее."),
        "next_steps": [
            "Проверить cron notes-ops / cron-backup-postgres.sh",
            "Смотреть /var/log/notes-pg-backup.log",
            "Запустить бэкап вручную на VPS",
        ],
    },
    "celery_failures": {
        "icon": "alert",
        "impact": ("Часть фоновых задач падает (GigaChat / импорт и т.д.)."),
        "next_steps": [
            "Открыть Celery panel → failed tasks",
            "Проверить квоту / credentials GigaChat",
            "retry_failed_descriptions при необходимости",
        ],
    },
    "secure_cookies": {
        "icon": "alert",
        "impact": (
            "Session/CSRF cookies без Secure — риск перехвата на HTTP."
        ),
        "next_steps": [
            "Удалить DJANGO_*_COOKIE_SECURE=False из .env",
            "Поставить DJANGO_ENFORCE_SECURE_COOKIES=True",
            "docker compose up -d --force-recreate web",
        ],
    },
    "https_redirect": {
        "icon": "alert",
        "impact": (
            "Django SSL redirect включён — ломает Next SSR (http://web) "
            "или HTTP->HTTPS больше не только на nginx."
        ),
        "next_steps": [
            "Поставить DJANGO_SECURE_SSL_REDIRECT=False",
            "Проверить docker/nginx/runtime.conf (return 301 https)",
            "bash scripts/check-https-redirect-smoke.sh",
        ],
    },
    "incidents": {
        "icon": "alert",
        "impact": (
            "Очередь disclosure (/hacked) растёт — нужен разбор в admin."
        ),
        "next_steps": [
            "Открыть /admin/incident/incident/?quarantine=yes",
            "Снять quarantine + TG или закрыть спам",
            "python manage.py purge_old_incidents --days 90 --dry-run",
        ],
    },
}


@dataclass(frozen=True)
class CheckResult:
    key: str
    label: str
    ok: bool
    detail: str

    def as_dict(self):
        return asdict(self)

    @property
    def icon(self):
        return CHECK_META.get(self.key, {}).get("icon", "alert")


def incident_for_check(check: CheckResult) -> dict:
    meta = CHECK_META.get(check.key, {})
    return {
        "check": check,
        "title": f"Incident: {check.label} failure",
        "summary": check.detail,
        "impact": meta.get("impact", "Сервис в деградированном состоянии."),
        "next_steps": meta.get(
            "next_steps",
            ["Проверить docker compose ps", "Смотреть логи сервиса"],
        ),
    }


def _check_database():
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()

        return CheckResult("database", "Database", True, "SELECT 1 ok")
    except Exception as error:  # noqa: BLE001
        return CheckResult(
            "database",
            "Database",
            False,
            _safe_detail(error),
        )


def _check_broker():
    url = (getattr(settings, "CELERY_BROKER_URL", "") or "").strip()
    if not url:
        return CheckResult(
            "broker",
            "Broker",
            False,
            "CELERY_BROKER_URL empty",
        )

    if url.startswith(("memory://", "filesystem://")):
        transport = url.split("://", 1)[0]
        return CheckResult(
            "broker",
            "Broker",
            True,
            f"local transport ({transport})",
        )

    try:
        with Connection(url) as conn:
            conn.ensure_connection(max_retries=1, timeout=2)

        kind = url.split("://", 1)[0]
        return CheckResult(
            "broker",
            "Broker",
            True,
            f"{kind} reachable",
        )
    except Exception as error:  # noqa: BLE001
        return CheckResult(
            "broker",
            "Broker",
            False,
            _safe_detail(error),
        )


def _check_celery_worker(*, timeout=3.0):
    try:
        replies = celery_app.control.inspect(timeout=timeout).ping() or {}
    except Exception as error:  # noqa: BLE001
        detail = _safe_detail(error, limit=180)
        return CheckResult(
            "celery",
            "Celery worker",
            False,
            f"inspect error: {detail}",
        )

    if replies:
        names = ", ".join(sorted(replies.keys()))
        return CheckResult("celery", "Celery worker", True, names)

    return CheckResult(
        "celery",
        "Celery worker",
        False,
        "no ping replies (worker down or memory broker)",
    )


def _check_disk(*, path=None):
    target = path or getattr(settings, "OPS_DISK_PATH", None) or "/"
    if target == "/" and os_name_is_windows():
        target = str(Path(settings.BASE_DIR).anchor or settings.BASE_DIR)

    try:
        usage = shutil.disk_usage(target)
    except OSError as error:
        return CheckResult("disk", "Disk", False, _safe_detail(error))

    used_pct = (
        int(round(100 * (usage.used / usage.total))) if usage.total else 0
    )
    free_gb = usage.free / (1024**3)
    level = core.ops_alerts.disk_alert_level(used_pct)
    detail = f"{used_pct}% used, {free_gb:.1f} GiB free ({target})"
    if level is None:
        return CheckResult("disk", "Disk", True, detail)

    if level == "crit":
        crit = core.ops_alerts.DISK_CRIT_PCT
        return CheckResult(
            "disk",
            "Disk",
            False,
            f"CRITICAL ≥{crit}% — {detail}",
        )

    warn = core.ops_alerts.DISK_WARN_PCT
    return CheckResult(
        "disk",
        "Disk",
        False,
        f"HIGH ≥{warn}% — {detail}",
    )


def os_name_is_windows():
    import os

    return os.name == "nt"


def _backup_dir():
    configured = getattr(settings, "OPS_BACKUP_DIR", None)
    if configured:
        return Path(configured)

    # Docker web: BASE_DIR=/app → /app/backups (bind-mounted from host).
    # Local monorepo: BASE_DIR=notes/ → sibling ../backups at repo root.
    candidates = (
        Path(settings.BASE_DIR) / "backups",
        Path(settings.BASE_DIR).resolve().parent / "backups",
    )
    for path in candidates:
        if path.is_dir():
            return path

    return candidates[0]


def _check_backup():
    backup_dir = _backup_dir()
    pattern = "scheduled_*.dump"
    newest = None
    if backup_dir.is_dir():
        dumps = sorted(
            backup_dir.glob(pattern),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        newest = dumps[0] if dumps else None

    max_days = core.ops_alerts.BACKUP_MAX_AGE_DAYS
    if newest is None:
        return CheckResult(
            "backup",
            "Postgres backup",
            False,
            f"no {pattern} in {backup_dir}",
        )

    age_seconds = time.time() - newest.stat().st_mtime
    age_days = int(age_seconds // 86400)
    detail = f"{newest.name} (~{age_days}d old)"
    if core.ops_alerts.backup_is_stale(age_seconds, max_age_days=max_days):
        return CheckResult(
            "backup",
            "Postgres backup",
            False,
            f"STALE (>{max_days}d) — {detail}",
        )

    return CheckResult("backup", "Postgres backup", True, detail)


def _check_failed_tasks(*, hours=24):
    if TaskResult is None:
        return CheckResult(
            "celery_failures",
            "Celery failures (24h)",
            True,
            "django-celery-results not installed",
        )

    since = timezone.now() - timedelta(hours=hours)
    try:
        count = TaskResult.objects.filter(
            status="FAILURE",
            date_done__gte=since,
        ).count()
    except Exception as error:  # noqa: BLE001
        return CheckResult(
            "celery_failures",
            "Celery failures (24h)",
            False,
            _safe_detail(error),
        )

    if count == 0:
        return CheckResult(
            "celery_failures",
            "Celery failures (24h)",
            True,
            "0 failed",
        )

    return CheckResult(
        "celery_failures",
        "Celery failures (24h)",
        False,
        f"{count} failed",
    )


def _check_api_health():
    """In-process liveness of the Django request path (DB already checked)."""
    return CheckResult("api", "API process", True, "Django responding")


def _check_secure_cookies():
    """Production session/CSRF cookies must use the Secure attribute."""
    if settings.DEBUG:
        return CheckResult(
            "secure_cookies",
            "Secure cookies",
            True,
            "skipped (DEBUG)",
        )

    session_ok = bool(settings.SESSION_COOKIE_SECURE)
    csrf_ok = bool(settings.CSRF_COOKIE_SECURE)
    if session_ok and csrf_ok:
        return CheckResult(
            "secure_cookies",
            "Secure cookies",
            True,
            "SESSION+CSRF Secure",
        )

    return CheckResult(
        "secure_cookies",
        "Secure cookies",
        False,
        (
            f"SESSION_COOKIE_SECURE={session_ok} "
            f"CSRF_COOKIE_SECURE={csrf_ok}"
        ),
    )


def _check_https_redirect():
    """Nginx owns HTTP->HTTPS; Django SECURE_SSL_REDIRECT must stay False."""
    if settings.DEBUG:
        return CheckResult(
            "https_redirect",
            "HTTPS redirect",
            True,
            "skipped (DEBUG)",
        )

    if settings.SECURE_SSL_REDIRECT:
        return CheckResult(
            "https_redirect",
            "HTTPS redirect",
            False,
            "SECURE_SSL_REDIRECT=True (must be False; nginx owns :80->443)",
        )

    return CheckResult(
        "https_redirect",
        "HTTPS redirect",
        True,
        "SECURE_SSL_REDIRECT=False (nginx owns HTTP->HTTPS)",
    )


def _check_incident_queue():
    """Disclosure queue snapshot for staff ops (not a hard infra failure)."""
    try:
        from incident.models import Incident
        from incident.spam import QUARANTINE_NOTE_PREFIX
    except Exception as exc:  # pragma: no cover - import guard
        return CheckResult(
            "incidents",
            "Incident queue",
            False,
            _safe_detail(f"import failed: {exc}"),
        )

    try:
        since = timezone.now() - timedelta(hours=24)
        new_open = Incident.objects.filter(
            status=Incident.Status.NEW,
        ).count()
        quarantine = (
            Incident.objects.filter(
                staff_notes__contains=QUARANTINE_NOTE_PREFIX,
            )
            .exclude(status=Incident.Status.CLOSED)
            .count()
        )
        created_24h = Incident.objects.filter(created_at__gte=since).count()
        closed_24h = Incident.objects.filter(
            status=Incident.Status.CLOSED,
            updated_at__gte=since,
        ).count()
    except Exception as exc:
        return CheckResult(
            "incidents",
            "Incident queue",
            False,
            _safe_detail(exc),
        )

    # Soft alert only when quarantine backlog is large.
    ok = quarantine < 10
    detail = (
        f"new={new_open} quarantine={quarantine} "
        f"created_24h={created_24h} closed_24h={closed_24h}"
    )
    return CheckResult("incidents", "Incident queue", ok, detail)


def collect_ops_status(*, celery_timeout=3.0):
    checks = [
        _check_api_health(),
        _check_database(),
        _check_broker(),
        _check_celery_worker(timeout=celery_timeout),
        _check_disk(),
        _check_backup(),
        _check_failed_tasks(),
        _check_secure_cookies(),
        _check_https_redirect(),
        _check_incident_queue(),
    ]
    overall_ok = all(item.ok for item in checks)
    ok_count = sum(1 for item in checks if item.ok)
    total = len(checks)
    failing = [item for item in checks if not item.ok]
    env_label = "local" if settings.DEBUG else "production"
    try:
        host_label = socket.gethostname() or "unknown"
    except OSError:
        host_label = "unknown"

    return {
        "ok": overall_ok,
        "checked_at": timezone.now(),
        "checks": checks,
        "ok_count": ok_count,
        "total_count": total,
        "fail_count": total - ok_count,
        "healthy_pct": int(round(100 * ok_count / total)) if total else 0,
        "failing": failing,
        "incident": incident_for_check(failing[0]) if failing else None,
        "environment": env_label,
        "host": host_label,
    }

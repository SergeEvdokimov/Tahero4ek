"""Pure helpers for ops alert thresholds (sync with host cron)."""

__all__ = [
    "BACKUP_MAX_AGE_DAYS",
    "CELERY_FAIL_THRESHOLD",
    "DISK_CRIT_PCT",
    "DISK_WARN_PCT",
    "HEALTH_FAIL_THRESHOLD",
    "OPS_COOLDOWN_MINUTES",
    "backup_is_stale",
    "celery_should_notify",
    "disk_alert_level",
    "health_should_notify",
]

OPS_COOLDOWN_MINUTES = 60
DISK_WARN_PCT = 85
DISK_CRIT_PCT = 95
BACKUP_MAX_AGE_DAYS = 4
HEALTH_FAIL_THRESHOLD = 3
CELERY_FAIL_THRESHOLD = 3


def disk_alert_level(used_pct, *, warn=DISK_WARN_PCT, crit=DISK_CRIT_PCT):
    """Return None, 'warn', or 'crit' for a used-disk percentage."""
    pct = int(used_pct)
    if pct >= crit:
        return "crit"

    if pct >= warn:
        return "warn"

    return None


def backup_is_stale(age_seconds, *, max_age_days=BACKUP_MAX_AGE_DAYS):
    return int(age_seconds) > int(max_age_days) * 86400


def health_should_notify(fail_count, *, threshold=HEALTH_FAIL_THRESHOLD):
    return int(fail_count) >= int(threshold)


def celery_should_notify(fail_count, *, threshold=CELERY_FAIL_THRESHOLD):
    return int(fail_count) >= int(threshold)

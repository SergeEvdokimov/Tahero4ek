__all__ = [
    "DEFAULT_BOT_RATING",
    "DEFAULT_MODE",
    "DEFAULT_OPPONENT_RATING",
    "DEFAULT_TIME_CONTROL",
    "MODES",
    "MODE_LABELS",
    "SOURCE_VERSION",
    "TIME_CONTROLS",
    "TIME_CONTROL_LABELS",
    "TIME_CONTROL_ORDER",
    "enabled",
    "service_timeout_seconds",
    "service_url",
]

import os

SOURCE_VERSION = "sergebot_v1"
DEFAULT_MODE = "me"
DEFAULT_TIME_CONTROL = "rapid"
DEFAULT_BOT_RATING = 1800.0
DEFAULT_OPPONENT_RATING = 1800.0
MODES = ("me", "in_form", "tilt")
MODE_LABELS = {
    "me": "Как я",
    "in_form": "Я в форме",
    "tilt": "Я в тильте",
}
# Ordered for UI; model/book prefer same bucket, then cross-TC fallback.
TIME_CONTROL_ORDER = ("bullet", "blitz", "rapid")
TIME_CONTROLS = frozenset(TIME_CONTROL_ORDER)
TIME_CONTROL_LABELS = {
    "bullet": "Пуля",
    "blitz": "Блиц",
    "rapid": "Рапид",
}


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default

    return raw.strip().lower() in {"1", "true", "yes", "on", "y", "t"}


def enabled() -> bool:
    return _env_bool("CHESS_SERGEBOT_ENABLED", False)


def service_url() -> str:
    configured = (os.environ.get("CHESS_SERGEBOT_SERVICE_URL") or "").strip()
    if configured:
        return configured.rstrip("/")

    return "http://sergebot:8091"


def service_timeout_seconds() -> float:
    raw = (
        os.environ.get("CHESS_SERGEBOT_RUNTIME_TIMEOUT_SECONDS") or "8"
    ).strip()
    try:
        return max(1.0, min(float(raw), 30.0))
    except ValueError:
        return 8.0

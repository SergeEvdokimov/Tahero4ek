__all__ = [
    "STEP_GAME",
    "STEP_IMPORT_DESCRIPTION",
    "STEP_IMPORT_PUBLISH",
    "STEP_IMPORT_TITLE",
    "STEP_IMPORT_URL",
    "STEP_LINK",
    "STEP_RETRY",
    "STEP_UNLINK_CONFIRM",
    "STEP_UNLINK_TARGET",
    "clear_state",
    "get_state",
    "set_state",
]

from django.core.cache import cache

STEP_LINK = "link_code"
STEP_IMPORT_URL = "import_url"
STEP_IMPORT_TITLE = "import_title"
STEP_IMPORT_DESCRIPTION = "import_description"
STEP_IMPORT_PUBLISH = "import_publish"
STEP_GAME = "game_lookup"
STEP_RETRY = "retry_target"
STEP_UNLINK_TARGET = "unlink_target"
STEP_UNLINK_CONFIRM = "unlink_confirm"

_STATE_TTL = 5 * 60


def _key(telegram_id: int) -> str:
    return f"tg_bot:conv:{telegram_id}"


def get_state(telegram_id: int) -> dict | None:
    raw = cache.get(_key(telegram_id))
    if not isinstance(raw, dict):
        return None

    step = raw.get("step")
    if not step:
        return None

    return raw


def set_state(telegram_id: int, *, step: str, data: dict | None = None):
    cache.set(
        _key(telegram_id),
        {"step": step, "data": data or {}},
        timeout=_STATE_TTL,
    )


def clear_state(telegram_id: int):
    cache.delete(_key(telegram_id))

__all__ = [
    "ADMIN_INTRO_SESSION_KEY",
    "admin_intro_allowed_next",
    "intro_video_url",
    "intro_video_version",
    "mark_admin_intro",
    "pop_admin_intro",
    "intro_video_context",
]

from pathlib import Path

from django.conf import settings
from django.contrib.staticfiles.storage import staticfiles_storage

ADMIN_INTRO_SESSION_KEY = "show_admin_intro"


def mark_admin_intro(request):
    """Arm one-shot admin welcome page after full 2FA login."""
    request.session[ADMIN_INTRO_SESSION_KEY] = True


def pop_admin_intro(request) -> bool:
    """Consume the one-shot flag (F5 on welcome will skip replay)."""
    session = getattr(request, "session", None)
    if session is None:
        return False

    return bool(session.pop(ADMIN_INTRO_SESSION_KEY, False))


def admin_intro_allowed_next(next_url: str) -> str:
    """Only allow same-origin relative /admin/ targets."""
    candidate = (next_url or "").strip() or "/admin/"
    if not candidate.startswith("/admin"):
        return "/admin/"

    if candidate.startswith("//") or "://" in candidate:
        return "/admin/"

    return candidate


def intro_video_version() -> str:
    path = Path(settings.BASE_DIR) / "static_dev" / "admin" / "intro.version"
    try:
        return path.read_text(encoding="utf-8").strip() or "1"
    except OSError:
        return "1"


def intro_video_url() -> str:
    """Static URL with cache-bust query (old 6MB copies otherwise stick)."""
    base = staticfiles_storage.url("admin/intro.mp4")
    sep = "&" if "?" in base else "?"
    return f"{base}{sep}v={intro_video_version()}"


def intro_video_context(request):
    return {
        "intro_video_url": intro_video_url(),
        "intro_video_version": intro_video_version(),
    }

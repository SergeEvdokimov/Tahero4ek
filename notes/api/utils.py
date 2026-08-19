__all__ = [
    "EVENT_TYPE_DISPLAY",
    "PLATFORM_DISPLAY",
    "RESULT_DISPLAY",
    "TIME_CONTROL_DISPLAY",
    "absolute_media",
    "absolute_static",
    "absolute_uri",
    "experience_document_download_url",
    "game_thumb_url",
    "safe_http_url",
]

from urllib.parse import urlparse

from django.templatetags.static import static
from django.urls import reverse

import download.tokens

PLATFORM_DISPLAY = {
    "lichess": "Lichess",
    "chesscom": "Chess.com",
}

TIME_CONTROL_DISPLAY = {
    "bullet": "Bullet",
    "blitz": "Blitz",
    "rapid": "Rapid",
    "classical": "Classical",
    "puzzle": "Пазлы",
}

RESULT_DISPLAY = {
    "win": "Победа",
    "loss": "Поражение",
    "draw": "Ничья",
}

EVENT_TYPE_DISPLAY = {
    "milestone": "Веха",
    "tournament": "Турнир",
    "practice": "Практика",
    "study": "Изучение",
    "current": "Текущий",
    "achievement": "Достижение",
}


def absolute_uri(request, path):
    if not path:
        return None

    value = str(path)
    if value.startswith(("http://", "https://")):
        parsed = urlparse(value)
        host = (parsed.hostname or "").lower()
        # Internal compose hostname must never reach the browser.
        if host in {"web", "localhost", "127.0.0.1"}:
            suffix = f"?{parsed.query}" if parsed.query else ""
            return f"{parsed.path or '/'}{suffix}"

        return value

    # Same-origin relative URLs work for both domain and raw VPS IP.
    if value.startswith("/"):
        return value

    return f"/{value}"


def absolute_static(request, relative_path):
    return absolute_uri(request, static(relative_path))


def absolute_media(request, file_field):
    if not file_field:
        return None

    try:
        name = file_field.name
        if not name:
            return None

        storage = getattr(file_field, "storage", None)
        if storage is not None and not storage.exists(name):
            return None

        return absolute_uri(request, file_field.url)
    except (ValueError, OSError):
        return None


def game_thumb_url(request, game):
    """Prefer existing main image, then cached Lichess board thumb."""
    return absolute_media(request, game.main_image) or absolute_media(
        request,
        game.board_thumb,
    )


def safe_http_url(value):
    if not value:
        return None

    try:
        parsed = urlparse(str(value).strip())
    except (ValueError, AttributeError):
        return None

    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None

    return str(value).strip()


def experience_document_download_url(_request, document_id, *, inline=False):
    """
    Same-origin relative paths with HMAC token so numeric IDs are not
    enough to scrape documents without first reading a published API page.
    """
    token = download.tokens.make_experience_document_token(document_id)
    if inline:
        path = reverse(
            "download:view_experience_document",
            kwargs={"document_id": document_id},
        )
    else:
        path = reverse(
            "download:download_experience_document",
            kwargs={"document_id": document_id},
        )

    return f"{path}?{download.tokens.DOWNLOAD_TOKEN_QUERY_PARAM}={token}"

__all__ = [
    "LICHESS_THUMB_MAX_BYTES",
    "fetch_lichess_board_thumb",
    "sync_lichess_board_thumbs",
]

import logging
import urllib.error
import urllib.request

import django.core.files.base

import chess.models
import chess.templatetags.chess_filters as chess_filters

logger = logging.getLogger(__name__)

LICHESS_THUMB_MAX_BYTES = 2 * 1024 * 1024
LICHESS_THUMB_TIMEOUT_SECONDS = 20
USER_AGENT = "notes-portfolio/1.0 (+https://tahero4ek.ru)"


def _thumbnail_url(lichess_id: str) -> str:
    return f"https://lichess.org/game/export/gif/thumbnail/{lichess_id}.gif"


def fetch_lichess_board_thumb(game, *, force=False) -> bool:
    """
    Download Lichess board thumbnail into game.board_thumb.

    Returns True when the game ends up with a board_thumb file.
    """
    if game.board_thumb and not force:
        return True

    if game.platform != chess.models.ChessRating.Platform.LICHESS:
        return bool(game.board_thumb)

    lichess_id = chess_filters.get_lichess_id(game.game_url)
    if not lichess_id:
        return False

    request = urllib.request.Request(
        _thumbnail_url(lichess_id),
        headers={"User-Agent": USER_AGENT, "Accept": "image/gif,image/*"},
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=LICHESS_THUMB_TIMEOUT_SECONDS,
        ) as response:
            content_type = (response.headers.get("Content-Type") or "").lower()
            if "gif" not in content_type and "image" not in content_type:
                logger.warning(
                    "Unexpected content-type for Lichess thumb %s: %s",
                    lichess_id,
                    content_type,
                )
                return False

            chunks = []
            total = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break

                total += len(chunk)
                if total > LICHESS_THUMB_MAX_BYTES:
                    logger.warning(
                        "Lichess thumb too large for %s (%s bytes)",
                        lichess_id,
                        total,
                    )
                    return False

                chunks.append(chunk)

            payload = b"".join(chunks)
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        logger.warning("Failed to fetch Lichess thumb %s: %s", lichess_id, exc)
        return False

    if not payload.startswith(b"GIF"):
        logger.warning("Lichess thumb for %s is not a GIF", lichess_id)
        return False

    filename = f"{game.slug or lichess_id}.gif"
    game.board_thumb.save(
        filename,
        django.core.files.base.ContentFile(payload),
        save=True,
    )
    return True


def sync_lichess_board_thumbs(*, force=False):
    """Fetch missing (or all if force) Lichess board thumbs. Returns counts."""
    queryset = (
        chess.models.SpecialGame.objects.filter(
            platform=chess.models.ChessRating.Platform.LICHESS,
        )
        .exclude(game_url__isnull=True)
        .exclude(game_url="")
    )

    ok = 0
    failed = 0
    skipped = 0

    for game in queryset.iterator():
        if game.board_thumb and not force:
            skipped += 1
            continue

        if fetch_lichess_board_thumb(game, force=force):
            ok += 1
        else:
            failed += 1

    return {"ok": ok, "failed": failed, "skipped": skipped}

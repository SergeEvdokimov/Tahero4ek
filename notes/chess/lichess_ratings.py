from __future__ import annotations

__all__ = [
    "LichessRatingSyncError",
    "SyncedRating",
    "RatingSyncResult",
    "fetch_lichess_profile",
    "sync_lichess_ratings",
]

from dataclasses import dataclass
import json
import logging
from typing import Any
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.db import transaction
from django.utils import timezone

import chess.cache
import chess.models

logger = logging.getLogger(__name__)

API_USER_URL = "https://lichess.org/api/user/{username}"
USER_AGENT = "notes-chess-ratings/1.0 (+https://tahero4ek.ru)"
TIMEOUT_SECONDS = 12

SUPPORTED_PERFS = {
    "bullet": chess.models.ChessRating.TimeControl.BULLET,
    "blitz": chess.models.ChessRating.TimeControl.BLITZ,
    "rapid": chess.models.ChessRating.TimeControl.RAPID,
    "classical": chess.models.ChessRating.TimeControl.CLASSICAL,
}


class LichessRatingSyncError(RuntimeError):
    def __init__(self, message: str, *, status_code: int = 502):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass(frozen=True)
class SyncedRating:
    time_control: str
    rating: int
    games_played: int
    changed: bool


@dataclass(frozen=True)
class RatingSyncResult:
    username: str
    ratings: tuple[SyncedRating, ...]
    puzzle_rating: int | None
    puzzle_changed: bool

    def as_dict(self) -> dict[str, Any]:
        return {
            "username": self.username,
            "ratings": [
                {
                    "time_control": item.time_control,
                    "rating": item.rating,
                    "games_played": item.games_played,
                    "changed": item.changed,
                }
                for item in self.ratings
            ],
            "puzzle": (
                {
                    "rating": self.puzzle_rating,
                    "changed": self.puzzle_changed,
                }
                if self.puzzle_rating is not None
                else None
            ),
        }


def fetch_lichess_profile(username: str) -> dict[str, Any]:
    username = (username or "").strip()
    if not username:
        raise LichessRatingSyncError(
            "Lichess username is not configured.",
            status_code=500,
        )

    url = API_USER_URL.format(username=urllib.parse.quote(username))
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=TIMEOUT_SECONDS,
        ) as response:
            raw = response.read(512 * 1024)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            raise LichessRatingSyncError(
                f"Lichess user {username!r} was not found.",
                status_code=404,
            ) from exc

        if exc.code == 429:
            raise LichessRatingSyncError(
                "Lichess rate limit reached. Try again in a minute.",
                status_code=503,
            ) from exc

        raise LichessRatingSyncError(
            f"Lichess returned HTTP {exc.code}.",
            status_code=502,
        ) from exc
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise LichessRatingSyncError(
            "Could not reach Lichess.",
            status_code=502,
        ) from exc

    try:
        payload = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise LichessRatingSyncError(
            "Lichess returned an invalid response.",
            status_code=502,
        ) from exc

    if not isinstance(payload, dict):
        raise LichessRatingSyncError(
            "Lichess returned an unexpected response.",
            status_code=502,
        )

    return payload


def _perf_rating(perfs: dict[str, Any], key: str) -> tuple[int, int] | None:
    perf = perfs.get(key)
    if not isinstance(perf, dict):
        return None

    rating = perf.get("rating")
    games = perf.get("games", 0)
    if not isinstance(rating, (int, float)):
        return None

    try:
        rating_int = int(round(float(rating)))
        games_int = max(0, int(games or 0))
    except (TypeError, ValueError):
        return None

    if rating_int <= 0:
        return None

    return rating_int, games_int


def _sync_chess_rating(
    *,
    time_control: str,
    rating: int,
    games_played: int,
) -> SyncedRating:
    obj, created = chess.models.ChessRating.objects.get_or_create(
        platform=chess.models.ChessRating.Platform.LICHESS,
        time_control=time_control,
        defaults={
            "rating": rating,
            "peak_rating": rating,
            "games_played": games_played,
            "is_active": True,
        },
    )

    if created:
        chess.models.RatingHistory.objects.create(
            platform=chess.models.ChessRating.Platform.LICHESS,
            rating_type=time_control,
            rating=rating,
            date=timezone.now().date(),
            games_played=games_played,
            win_rate=obj.win_rate,
            event="Импорт рейтинга Lichess",
            event_type="current",
            notes=f"Начальное значение рейтинга: {rating}",
        )
        return SyncedRating(
            time_control=time_control,
            rating=rating,
            games_played=games_played,
            changed=True,
        )

    previous_rating = obj.rating
    obj.rating = rating
    obj.games_played = games_played
    obj.peak_rating = max(obj.peak_rating or 0, rating)
    obj.is_active = True
    obj.save(
        update_fields=[
            "rating",
            "games_played",
            "peak_rating",
            "is_active",
            "last_updated",
        ],
    )
    return SyncedRating(
        time_control=time_control,
        rating=rating,
        games_played=games_played,
        changed=previous_rating != rating,
    )


def _sync_puzzle_rating(*, rating: int, games: int) -> bool:
    obj = (
        chess.models.ChessPuzzle.objects.filter(
            platform=chess.models.ChessPuzzle.Platform.LICHESS,
        )
        .order_by("pk")
        .first()
    )

    if obj is None:
        chess.models.ChessPuzzle.objects.create(
            platform=chess.models.ChessPuzzle.Platform.LICHESS,
            puzzle_rating=rating,
            peak_puzzle_rating=rating,
            puzzles_solved=games,
        )
        chess.models.RatingHistory.objects.create(
            platform=chess.models.ChessRating.Platform.LICHESS,
            rating_type=chess.models.RatingHistory.RatingType.PUZZLE,
            rating=rating,
            date=timezone.now().date(),
            games_played=games,
            event="Импорт рейтинга пазлов Lichess",
            event_type="current",
            notes=f"Начальное значение рейтинга пазлов: {rating}",
        )
        return True

    previous_rating = obj.puzzle_rating
    obj.puzzle_rating = rating
    obj.peak_puzzle_rating = max(obj.peak_puzzle_rating or 0, rating)
    if games > 0:
        obj.puzzles_solved = games

    obj.save()

    if previous_rating != rating:
        chess.models.RatingHistory.objects.create(
            platform=chess.models.ChessRating.Platform.LICHESS,
            rating_type=chess.models.RatingHistory.RatingType.PUZZLE,
            rating=rating,
            date=timezone.now().date(),
            games_played=obj.puzzles_solved,
            win_rate=obj.success_rate,
            event=f"Обновление рейтинга пазлов {previous_rating} → {rating}",
            event_type="practice",
            notes=f"Рейтинг пазлов изменился с {previous_rating} на {rating}",
        )
        return True

    return False


def sync_lichess_ratings(username: str | None = None) -> RatingSyncResult:
    username = (username or settings.LICHESS_USERNAME).strip()
    profile = fetch_lichess_profile(username)

    perfs = profile.get("perfs")
    if not isinstance(perfs, dict):
        raise LichessRatingSyncError(
            "Lichess profile does not contain rating data.",
            status_code=502,
        )

    synced: list[SyncedRating] = []
    puzzle_rating: int | None = None
    puzzle_changed = False

    with transaction.atomic():
        for perf_key, time_control in SUPPORTED_PERFS.items():
            parsed = _perf_rating(perfs, perf_key)
            if parsed is None:
                continue

            rating, games = parsed
            synced.append(
                _sync_chess_rating(
                    time_control=time_control,
                    rating=rating,
                    games_played=games,
                ),
            )

        puzzle = _perf_rating(perfs, "puzzle")
        if puzzle is not None:
            puzzle_rating, puzzle_games = puzzle
            puzzle_changed = _sync_puzzle_rating(
                rating=puzzle_rating,
                games=puzzle_games,
            )

    chess.cache.invalidate_chess_payload_cache()

    if not synced and puzzle_rating is None:
        raise LichessRatingSyncError(
            "No supported Lichess ratings were found.",
            status_code=502,
        )

    logger.info(
        "Lichess ratings synced username=%s controls=%s puzzle=%s",
        username,
        [item.time_control for item in synced],
        puzzle_rating,
    )
    return RatingSyncResult(
        username=username,
        ratings=tuple(synced),
        puzzle_rating=puzzle_rating,
        puzzle_changed=puzzle_changed,
    )

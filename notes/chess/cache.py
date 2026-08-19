__all__ = [
    "CHESS_GAMES_ARCHIVE_CACHE_KEY",
    "CHESS_HOME_CACHE_KEY",
    "CHESS_PAYLOAD_CACHE_TTL",
    "CHESS_TIMELINE_CACHE_KEY",
    "CHESS_TIMELINE_EVENTS_CACHE_PREFIX",
    "invalidate_chess_games_cache",
    "invalidate_chess_payload_cache",
    "timeline_events_cache_key",
]

import django.core.cache

# v3: media URLs are same-origin relative paths (IP + domain safe).
CHESS_TIMELINE_CACHE_KEY = "chess:timeline:v3"
CHESS_HOME_CACHE_KEY = "chess:home:v3"
CHESS_GAMES_ARCHIVE_CACHE_KEY = "chess:games:archive:v3"
CHESS_TIMELINE_EVENTS_CACHE_PREFIX = "chess:timeline:events:v3"
CHESS_PAYLOAD_CACHE_TTL = 600  # 10 minutes


def timeline_events_cache_key(series: str) -> str:
    return f"{CHESS_TIMELINE_EVENTS_CACHE_PREFIX}:{(series or '').strip()}"


def _timeline_events_series_cache_keys():
    import chess.models

    series_keys = {
        f"{platform}_{rating_type}"
        for platform, rating_type in (
            chess.models.RatingHistory.objects.values_list(
                "platform",
                "rating_type",
            ).distinct()
        )
    }
    series_keys.add("")
    return [timeline_events_cache_key(series) for series in series_keys]


def invalidate_chess_payload_cache(**_kwargs):
    """Drop cached chess API payloads after rating/history writes."""
    django.core.cache.cache.delete_many(
        [
            CHESS_TIMELINE_CACHE_KEY,
            CHESS_HOME_CACHE_KEY,
            *_timeline_events_series_cache_keys(),
        ],
    )


def invalidate_chess_games_cache(**_kwargs):
    """Drop games archive (+ home featured) after SpecialGame writes."""
    django.core.cache.cache.delete_many(
        [CHESS_GAMES_ARCHIVE_CACHE_KEY, CHESS_HOME_CACHE_KEY],
    )

__all__ = [
    "ChessGameDetailView",
    "ChessGamesListView",
    "ChessHomeView",
    "ChessTimelineEventsView",
    "ChessTimelineView",
    "attach_series_deltas",
    "build_games_list_payload",
    "build_home_payload",
    "build_lichess_payload",
    "build_timeline_events_page",
    "build_timeline_payload",
    "is_default_games_archive_request",
    "parse_timeline_series_key",
    "previous_rating_in_stream",
    "serialize_best_rating",
    "serialize_featured_game",
    "serialize_game_card",
    "serialize_game_detail",
    "serialize_puzzle",
    "serialize_rating",
    "serialize_timeline_point",
    "should_cache_timeline_events_page",
]

import django.core.cache
import django.core.paginator
import django.db.models
import django.utils.timezone
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.utils import (
    absolute_media,
    EVENT_TYPE_DISPLAY,
    game_thumb_url,
    PLATFORM_DISPLAY,
    RESULT_DISPLAY,
    safe_http_url,
    TIME_CONTROL_DISPLAY,
)
import chess.cache
import chess.models
import chess.templatetags.chess_filters as chess_filters

GAMES_PAGE_SIZE = 5
TIMELINE_EVENTS_PAGE_SIZE = 5
ALLOWED_GAME_SORTS = {
    "date_played",
    "-date_played",
    "my_rating",
    "-my_rating",
    "moves",
    "-moves",
}


def serialize_rating(rating):
    return {
        "platform": rating.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            rating.platform,
            rating.platform,
        ),
        "time_control": rating.time_control,
        "time_control_display": TIME_CONTROL_DISPLAY.get(
            rating.time_control,
            rating.time_control,
        ),
        "rating": rating.rating,
        "peak_rating": rating.peak_rating,
        "games_played": rating.games_played,
        "win_rate": rating.win_rate,
        "last_updated": rating.last_updated,
        "is_active": rating.is_active,
        "rating_class": rating.rating_class,
    }


def serialize_best_rating(rating):
    if rating is None:
        return None

    return {
        "platform": rating.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            rating.platform,
            rating.platform,
        ),
        "time_control": rating.time_control,
        "time_control_display": TIME_CONTROL_DISPLAY.get(
            rating.time_control,
            rating.time_control,
        ),
        "rating": rating.rating,
    }


def serialize_puzzle(puzzle):
    return {
        "platform": puzzle.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            puzzle.platform,
            puzzle.platform,
        ),
        "puzzle_rating": puzzle.puzzle_rating,
        "peak_puzzle_rating": puzzle.peak_puzzle_rating,
        "puzzles_solved": puzzle.puzzles_solved,
        "success_rate": puzzle.success_rate,
        "last_updated": puzzle.last_updated,
    }


def serialize_featured_game(request, game):
    return {
        "slug": game.slug,
        "title": game.title,
        "date_played": game.date_played,
        "opponent": game.opponent,
        "result": game.result,
        "result_display": RESULT_DISPLAY.get(game.result, game.result),
        "platform": game.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            game.platform,
            game.platform,
        ),
        "time_control": game.time_control,
        "time_control_display": TIME_CONTROL_DISPLAY.get(
            game.time_control,
            game.time_control,
        ),
        "my_accuracy": game.my_accuracy,
        "short_description": game.short_description,
        "game_url": safe_http_url(game.game_url),
        "thumb_url": game_thumb_url(request, game),
    }


def serialize_game_card(request, game):
    return {
        "slug": game.slug,
        "title": game.title,
        "main_image_url": absolute_media(request, game.main_image),
        "thumb_url": game_thumb_url(request, game),
        "result": game.result,
        "result_display": RESULT_DISPLAY.get(game.result, game.result),
        "platform": game.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            game.platform,
            game.platform,
        ),
        "date_played": game.date_played,
        "opponent": game.opponent,
        "time_control": game.time_control,
        "time_control_display": TIME_CONTROL_DISPLAY.get(
            game.time_control,
            game.time_control,
        ),
        "opening": game.opening,
        "short_description": game.short_description,
        "my_rating": game.my_rating,
        "opponent_rating": game.opponent_rating,
        "rating_delta": game.rating_delta,
        "moves": game.moves,
        "my_accuracy": game.my_accuracy,
    }


def build_lichess_payload(game):
    game_url = safe_http_url(game.game_url)
    if game.platform != "lichess" or not game_url:
        return None

    lichess_id = chess_filters.get_lichess_id(game_url)
    if not lichess_id:
        return None

    color = chess_filters.get_lichess_color(game_url) or None
    embed_path = f"https://lichess.org/embed/game/{lichess_id}"
    if color in ("white", "black"):
        embed_url = f"{embed_path}/{color}?theme=auto&bg=light"
    else:
        embed_url = f"{embed_path}?theme=auto&bg=light"

    return {
        "id": lichess_id,
        "color": color,
        "embed_url": embed_url,
    }


def serialize_game_detail(request, game, similar_games):
    return {
        "slug": game.slug,
        "title": game.title,
        "date_played": game.date_played,
        "opponent": game.opponent,
        "opponent_rating": game.opponent_rating,
        "my_rating": game.my_rating,
        "result": game.result,
        "result_display": RESULT_DISPLAY.get(game.result, game.result),
        "result_color": game.result_color,
        "rating_delta": game.rating_delta,
        "platform": game.platform,
        "platform_display": PLATFORM_DISPLAY.get(
            game.platform,
            game.platform,
        ),
        "time_control": game.time_control,
        "time_control_display": TIME_CONTROL_DISPLAY.get(
            game.time_control,
            game.time_control,
        ),
        "opening": game.opening,
        "moves": game.moves,
        "my_accuracy": game.my_accuracy,
        "opponent_accuracy": game.opponent_accuracy,
        "description": game.description,
        "pgn": game.pgn,
        "game_url": safe_http_url(game.game_url),
        "main_image_url": absolute_media(request, game.main_image),
        "thumb_url": game_thumb_url(request, game),
        "lichess": build_lichess_payload(game),
        "similar_games": [
            {
                "slug": item.slug,
                "title": item.title,
                "date_played": item.date_played,
                "platform": item.platform,
                "platform_display": PLATFORM_DISPLAY.get(
                    item.platform,
                    item.platform,
                ),
                "result": item.result,
                "result_display": RESULT_DISPLAY.get(item.result, item.result),
                "opponent": item.opponent,
                "my_rating": item.my_rating,
                "thumb_url": game_thumb_url(request, item),
            }
            for item in similar_games
        ],
    }


def serialize_timeline_point(record, *, delta):
    platform_display = PLATFORM_DISPLAY.get(
        record.platform,
        record.platform,
    )
    rating_type_display = TIME_CONTROL_DISPLAY.get(
        record.rating_type,
        record.rating_type,
    )
    return {
        "date": record.date.isoformat(),
        "created_at": record.created_at.isoformat(),
        "rating": record.rating,
        "delta": delta,
        "event": record.event or f"Рейтинг {rating_type_display}",
        "type": record.event_type,
        "type_display": EVENT_TYPE_DISPLAY.get(
            record.event_type,
            record.event_type,
        ),
        "platform": platform_display,
        "rating_type": rating_type_display,
        "platform_raw": record.platform,
        "rating_type_raw": record.rating_type,
        "games_played": record.games_played,
        "win_rate": record.win_rate,
        "notes": record.notes,
    }


def previous_rating_in_stream(record):
    earlier = django.db.models.Q(date__lt=record.date) | django.db.models.Q(
        date=record.date,
        pk__lt=record.pk,
    )
    qs = chess.models.RatingHistory.objects.filter(
        platform=record.platform,
        rating_type=record.rating_type,
    ).filter(earlier)
    return qs.order_by("-date", "-pk").values_list("rating", flat=True).first()


def attach_series_deltas(points):
    previous_rating = None
    for point in points:
        if previous_rating is None:
            point["delta"] = None
        else:
            point["delta"] = point["rating"] - previous_rating

        previous_rating = point["rating"]


def parse_timeline_series_key(series_key: str) -> tuple[str, str]:
    raw = (series_key or "").strip()
    if "_" not in raw:
        return "", ""

    platform, rating_type = raw.split("_", 1)
    return platform.strip(), rating_type.strip()


def _parse_page_number(page) -> int:
    try:
        return int(page)
    except (TypeError, ValueError):
        return 1


def should_cache_timeline_events_page(
    *,
    series="",
    platform="",
    rating_type="",
    page=1,
) -> bool:
    """Cache page-1 requests keyed by series (no loose platform filters)."""
    if _parse_page_number(page) != 1:
        return False

    if (platform or "").strip() or (rating_type or "").strip():
        return False

    return True


def build_timeline_events_page(
    *,
    series="",
    platform="",
    rating_type="",
    page=1,
):
    series = (series or "").strip()
    platform = (platform or "").strip()
    rating_type = (rating_type or "").strip()
    cacheable = should_cache_timeline_events_page(
        series=series,
        platform=platform,
        rating_type=rating_type,
        page=page,
    )
    if cacheable:
        cache_key = chess.cache.timeline_events_cache_key(series)
        cached = django.core.cache.cache.get(cache_key)
        if cached is not None:
            return cached

    series_platform, series_rating_type = parse_timeline_series_key(series)
    platform_filter = series_platform or platform
    rating_type_filter = series_rating_type or rating_type

    events = chess.models.RatingHistory.objects.all()
    if platform_filter:
        events = events.filter(platform=platform_filter)

    if rating_type_filter:
        events = events.filter(rating_type=rating_type_filter)

    events = events.order_by("-date", "-pk")
    paginator = django.core.paginator.Paginator(
        events,
        TIMELINE_EVENTS_PAGE_SIZE,
    )
    page_obj = paginator.get_page(page)

    results = []
    for record in page_obj.object_list:
        previous_rating = previous_rating_in_stream(record)
        delta = (
            None
            if previous_rating is None
            else record.rating - previous_rating
        )
        results.append(serialize_timeline_point(record, delta=delta))

    payload = {
        "count": paginator.count,
        "page": page_obj.number,
        "page_size": TIMELINE_EVENTS_PAGE_SIZE,
        "num_pages": paginator.num_pages,
        "filters": {
            "series": series,
            "platform": platform_filter,
            "rating_type": rating_type_filter,
        },
        "results": results,
    }
    if cacheable:
        django.core.cache.cache.set(
            chess.cache.timeline_events_cache_key(series),
            payload,
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

    return payload


def build_timeline_payload():
    cached = django.core.cache.cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY)
    if cached is not None:
        return cached

    rating_history = chess.models.RatingHistory.objects.all().order_by(
        "date",
        "platform",
        "rating_type",
        "pk",
    )
    rating_history_exists = rating_history.exists()
    timeline_data = []
    dropdown_options = []
    series = {}
    seen_keys = set()

    for record in rating_history:
        key = f"{record.platform}_{record.rating_type}"
        point = serialize_timeline_point(record, delta=None)
        timeline_data.append(point)
        series.setdefault(key, {"points": [], "stats": {}})
        series[key]["points"].append(point)

        if key not in seen_keys:
            seen_keys.add(key)
            platform_display = point["platform"]
            rating_type_display = point["rating_type"]
            dropdown_options.append(
                {
                    "key": key,
                    "display": f"{platform_display} {rating_type_display}",
                },
            )

    for key, bucket in series.items():
        points = bucket["points"]
        if not points:
            continue

        attach_series_deltas(points)

        ratings = [item["rating"] for item in points]
        first_rating = points[0]["rating"]
        last_rating = points[-1]["rating"]
        rating_change = last_rating - first_rating
        change_percentage = (
            (rating_change / first_rating * 100) if first_rating > 0 else 0
        )
        best_rating = max(ratings)
        worst_rating = min(ratings)
        bucket["stats"] = {
            "total_records": len(points),
            "rating_change": rating_change,
            "change_percentage": change_percentage,
            "best_rating": best_rating,
            "worst_rating": worst_rating,
            "best_date": points[ratings.index(best_rating)]["date"],
            "worst_date": points[ratings.index(worst_rating)]["date"],
        }

    current_ratings = [
        {
            "platform": rating.platform,
            "platform_display": PLATFORM_DISPLAY.get(
                rating.platform,
                rating.platform,
            ),
            "time_control": rating.time_control,
            "time_control_display": TIME_CONTROL_DISPLAY.get(
                rating.time_control,
                rating.time_control,
            ),
            "rating": rating.rating,
            "games_played": rating.games_played,
            "win_rate": rating.win_rate,
        }
        for rating in chess.models.ChessRating.objects.filter(is_active=True)
    ]

    payload = {
        "page_title": "Прогресс рейтинга",
        "current_year": django.utils.timezone.now().year,
        "rating_history_exists": rating_history_exists,
        "dropdown_options": dropdown_options,
        "series": series,
        "timeline_data": timeline_data,
        "current_ratings": current_ratings,
    }
    django.core.cache.cache.set(
        chess.cache.CHESS_TIMELINE_CACHE_KEY,
        payload,
        chess.cache.CHESS_PAYLOAD_CACHE_TTL,
    )
    return payload


def build_home_payload(request):
    cached = django.core.cache.cache.get(chess.cache.CHESS_HOME_CACHE_KEY)
    if cached is not None:
        return cached

    ratings = list(chess.models.ChessRating.objects.get_ratings())
    puzzles = chess.models.ChessPuzzle.objects.get_puzzles()
    featured_games = chess.models.SpecialGame.objects.get_featured_games()

    lichess_ratings = [r for r in ratings if r.platform == "lichess"]
    chesscom_ratings = [r for r in ratings if r.platform == "chesscom"]

    total_games = max((r.games_played for r in ratings), default=0)

    def average(items):
        if not items:
            return 0

        return round(sum(item.rating for item in items) / len(items), 1)

    def best(items):
        if not items:
            return None

        return max(items, key=lambda item: item.rating)

    payload = {
        "page_title": "Шахматный профиль",
        "current_year": django.utils.timezone.now().year,
        "stats": {
            "total_active_ratings": chess.models.ChessRating.objects.filter(
                is_active=True,
            ).count(),
            "total_games": total_games,
            "total_puzzles": chess.models.ChessPuzzle.objects.count(),
            "avg_lichess_rating": average(lichess_ratings),
            "avg_chesscom_rating": average(chesscom_ratings),
            "last_updated": (ratings[0].last_updated if ratings else None),
        },
        "best_lichess": serialize_best_rating(best(lichess_ratings)),
        "best_chesscom": serialize_best_rating(best(chesscom_ratings)),
        "lichess_ratings": [
            serialize_rating(item) for item in lichess_ratings
        ],
        "chesscom_ratings": [
            serialize_rating(item) for item in chesscom_ratings
        ],
        "puzzles": [serialize_puzzle(item) for item in puzzles],
        "featured_games": [
            serialize_featured_game(request, item) for item in featured_games
        ],
    }
    django.core.cache.cache.set(
        chess.cache.CHESS_HOME_CACHE_KEY,
        payload,
        chess.cache.CHESS_PAYLOAD_CACHE_TTL,
    )
    return payload


class ChessHomeView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(build_home_payload(request))


class ChessTimelineView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(build_timeline_payload())


class ChessTimelineEventsView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            build_timeline_events_page(
                series=request.query_params.get("series", ""),
                platform=request.query_params.get("platform", ""),
                rating_type=request.query_params.get("rating_type", ""),
                page=request.query_params.get("page", 1),
            ),
        )


def is_default_games_archive_request(
    *,
    platform="",
    result="",
    time_control="",
    search="",
    sort="-date_played",
    page=1,
) -> bool:
    """Match the archive's initial fetch: page 1, no filters, default sort."""
    if _parse_page_number(page) != 1:
        return False

    if (
        (platform or "").strip()
        or (result or "").strip()
        or (time_control or "").strip()
        or (search or "").strip()
    ):
        return False

    sort_by = (sort or "").strip() or "-date_played"
    return sort_by == "-date_played"


def build_games_list_payload(
    request,
    *,
    platform="",
    result="",
    time_control="",
    search="",
    sort="-date_played",
    page=1,
):
    platform_filter = platform or ""
    result_filter = result or ""
    time_control_filter = time_control or ""
    search_query = search or ""
    sort_by = sort or "-date_played"
    cacheable = is_default_games_archive_request(
        platform=platform_filter,
        result=result_filter,
        time_control=time_control_filter,
        search=search_query,
        sort=sort_by,
        page=page,
    )
    if cacheable:
        cached = django.core.cache.cache.get(
            chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY,
        )
        if cached is not None:
            return cached

    games = chess.models.SpecialGame.objects.filter(ready_to_publish=True)

    if platform_filter:
        games = games.filter(platform=platform_filter)

    if result_filter:
        games = games.filter(result=result_filter)

    if time_control_filter:
        games = games.filter(time_control=time_control_filter)

    if search_query:
        games = games.filter(
            django.db.models.Q(title__icontains=search_query)
            | django.db.models.Q(description__icontains=search_query)
            | django.db.models.Q(opponent__icontains=search_query)
            | django.db.models.Q(opening__icontains=search_query),
        )

    if sort_by in ALLOWED_GAME_SORTS:
        games = games.order_by(sort_by)
    else:
        sort_by = "-date_played"

    paginator = django.core.paginator.Paginator(games, GAMES_PAGE_SIZE)
    page_obj = paginator.get_page(page)

    payload = {
        "count": paginator.count,
        "page": page_obj.number,
        "page_size": GAMES_PAGE_SIZE,
        "num_pages": paginator.num_pages,
        "filters": {
            "platform": platform_filter,
            "result": result_filter,
            "time_control": time_control_filter,
            "search": search_query,
            "sort": sort_by,
        },
        "filter_choices": {
            "platform": [
                ["lichess", "Lichess"],
                ["chesscom", "Chess.com"],
            ],
            "result": [
                ["win", "Победа"],
                ["draw", "Ничья"],
                ["loss", "Поражение"],
            ],
            "time_control": [
                ["blitz", "Блиц"],
                ["rapid", "Рапид"],
                ["classical", "Классика"],
                ["bullet", "Пуля"],
            ],
            "sort": [
                ["-date_played", "Сначала новые"],
                ["date_played", "Сначала старые"],
                ["-my_rating", "Высокий рейтинг"],
                ["my_rating", "Низкий рейтинг"],
                ["-moves", "Много ходов"],
                ["moves", "Мало ходов"],
            ],
        },
        "results": [
            serialize_game_card(request, game) for game in page_obj.object_list
        ],
    }
    if cacheable:
        django.core.cache.cache.set(
            chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY,
            payload,
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

    return payload


class ChessGamesListView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            build_games_list_payload(
                request,
                platform=request.query_params.get("platform", ""),
                result=request.query_params.get("result", ""),
                time_control=request.query_params.get("time_control", ""),
                search=request.query_params.get("search", ""),
                sort=request.query_params.get("sort", "-date_played"),
                page=request.query_params.get("page", 1),
            ),
        )


class ChessGameDetailView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, slug):
        try:
            game = chess.models.SpecialGame.objects.get(
                slug=slug,
                ready_to_publish=True,
            )
        except chess.models.SpecialGame.DoesNotExist:
            return Response(
                {"detail": "Not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        similar_games = (
            chess.models.SpecialGame.objects.filter(
                ready_to_publish=True,
            )
            .filter(
                django.db.models.Q(opening__icontains=game.opening)
                | django.db.models.Q(opponent__icontains=game.opponent)
                | django.db.models.Q(time_control=game.time_control),
            )
            .exclude(pk=game.pk)[:4]
        )

        return Response(
            serialize_game_detail(
                request,
                game,
                similar_games,
            ),
        )

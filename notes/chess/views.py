__all__ = [
    "chess_home",
    "chess_timeline",
    "chess_games_list",
    "chess_game_detail",
]


import django.core.paginator
import django.db.models
import django.shortcuts
import django.utils.timezone

import chess.models


def chess_home(request):
    """Главная страница шахматного приложения"""

    total_active_ratings = chess.models.ChessRating.objects.filter(
        is_active=True,
    ).count()
    total_puzzles = chess.models.ChessPuzzle.objects.count()

    ratings = chess.models.ChessRating.objects.get_ratings()
    puzzles = chess.models.ChessPuzzle.objects.get_puzzles()
    featured_games = chess.models.SpecialGame.objects.get_featured_games()

    # Группировка
    lichess_ratings = [r for r in ratings if r.platform == "lichess"]
    chesscom_ratings = [r for r in ratings if r.platform == "chesscom"]

    # Статистика
    total_games = 0
    if ratings.exists():
        total_games = max(r.games_played for r in ratings)

    # Средние рейтинги
    def calculate_average(ratings_list):
        if not ratings_list:
            return 0

        return round(
            sum(r.rating for r in ratings_list) / len(ratings_list),
            1,
        )

    avg_lichess = calculate_average(lichess_ratings)
    avg_chesscom = calculate_average(chesscom_ratings)

    # Лучший рейтинг
    def get_best_rating(ratings_list):
        if not ratings_list:
            return None

        return max(ratings_list, key=lambda x: x.rating)

    best_lichess = get_best_rating(lichess_ratings)
    best_chesscom = get_best_rating(chesscom_ratings)

    # Форматируем отображение платформ
    def format_platform(platform):
        return "Lichess" if platform == "lichess" else "Chess.com"

    def format_time_control(time_control):
        controls = {
            "bullet": "Bullet",
            "blitz": "Blitz",
            "rapid": "Rapid",
            "classical": "Classical",
        }
        return controls.get(time_control, time_control)

    def format_result(result):
        results = {"win": "Победа", "loss": "Поражение", "draw": "Ничья"}
        return results.get(result, result)

    # Подготавливаем отформатированные рейтинги
    def prepare_ratings_for_display(ratings_queryset):
        """Подготавливает рейтинги для отображения
        с отформатированными полями"""
        prepared_ratings = []
        for rating in ratings_queryset:
            prepared_ratings.append(
                {
                    "object": rating,
                    "time_control_display": format_time_control(
                        rating.time_control,
                    ),
                    "platform_display": format_platform(rating.platform),
                },
            )

        return prepared_ratings

    def prepare_puzzles_for_display(puzzles_queryset):
        """Подготавливает пазлы для отображения с отформатированными полями"""
        prepared_puzzles = []
        for puzzle in puzzles_queryset:
            prepared_puzzles.append(
                {
                    "object": puzzle,
                    "platform_display": format_platform(puzzle.platform),
                },
            )

        return prepared_puzzles

    # Подготавливаем featured_games для отображения
    featured_games_display = []
    for game in featured_games:
        featured_games_display.append(
            {
                "object": game,
                "platform_display": format_platform(game.platform),
                "time_control_display": format_time_control(game.time_control),
                "result_display": format_result(game.result),
            },
        )

    context = {
        # Рейтинги (вместе с объектами и отформатированными данными)
        "lichess_ratings_display": prepare_ratings_for_display(
            lichess_ratings,
        ),
        "chesscom_ratings_display": prepare_ratings_for_display(
            chesscom_ratings,
        ),
        # Оригинальные queryset для совместимости
        "lichess_ratings": lichess_ratings,
        "chesscom_ratings": chesscom_ratings,
        # Пазлы
        "puzzles_display": prepare_puzzles_for_display(puzzles),
        "puzzles": puzzles,
        # Игры для показа
        "featured_games": featured_games,
        "featured_games_display": featured_games_display,
        # Статистика
        "total_games": total_games,
        "total_active_ratings": total_active_ratings,
        "total_puzzles": total_puzzles,
        "avg_lichess_rating": avg_lichess,
        "avg_chesscom_rating": avg_chesscom,
        "best_lichess": best_lichess,
        "best_chesscom": best_chesscom,
        "last_updated": (
            ratings.first().last_updated if ratings.exists() else None
        ),
        # Функции для использования в шаблоне
        "format_platform": format_platform,
        "format_time_control": format_time_control,
        "format_result": format_result,
        # Мета-информация
        "page_title": "Шахматный профиль",
        "current_year": django.utils.timezone.now().year,
    }

    return django.shortcuts.render(request, "chess/home.html", context)


def chess_timeline(request):
    """Страница с временным графом событий"""

    # Получаем историю рейтингов
    rating_history = chess.models.RatingHistory.objects.all().order_by(
        "date",
        "platform",
        "rating_type",
    )

    # Инициализируем переменные
    timeline_data = []  # Для обратной совместимости
    formatted_dropdown_options = []
    rating_history_exists = rating_history.exists()

    all_history_by_type = {}
    all_history_stats = {}

    if rating_history_exists:
        # Собираем уникальные ключи для dropdown
        seen_keys = set()

        for record in rating_history:
            key = f"{record.platform}_{record.rating_type}"

            # Добавляем в данные для графика
            if key not in all_history_by_type:
                all_history_by_type[key] = []

            # Форматируем для отображения
            platform_display = (
                "Lichess" if record.platform == "lichess" else "Chess.com"
            )

            rating_type_map = {
                "bullet": "Bullet",
                "blitz": "Blitz",
                "rapid": "Rapid",
                "classical": "Classical",
                "puzzle": "Пазлы",
            }
            rating_type_display = rating_type_map.get(
                record.rating_type,
                record.rating_type,
            )

            # Для обратной совместимости - добавляем в timeline_data
            timeline_data.append(
                {
                    "date": record.date.isoformat(),
                    "created_at": record.created_at.isoformat(),
                    "rating": record.rating,
                    "event": record.event or f"Рейтинг {rating_type_display}",
                    "type": record.event_type,
                    "type_display": record.get_type_display,
                    "platform": platform_display,
                    "rating_type": rating_type_display,
                    "platform_raw": record.platform,
                    "rating_type_raw": record.rating_type,
                    "games_played": record.games_played,
                    "win_rate": record.win_rate,
                    "notes": record.notes,
                },
            )

            # Для нового формата
            all_history_by_type[key].append(
                {
                    "date": record.date.isoformat(),
                    "created_at": record.created_at.isoformat(),
                    "rating": record.rating,
                    "event": record.event or f"Рейтинг {rating_type_display}",
                    "type": record.event_type,
                    "platform": platform_display,
                    "rating_type": rating_type_display,
                    "platform_raw": record.platform,
                    "rating_type_raw": record.rating_type,
                    "games_played": record.games_played,
                    "win_rate": record.win_rate,
                    "notes": record.notes,
                },
            )

            # Формируем dropdown опции
            if key not in seen_keys:
                seen_keys.add(key)
                formatted_dropdown_options.append(
                    {
                        "key": key,
                        "display": f"{platform_display} {rating_type_display}",
                    },
                )

        # Рассчитываем статистику для каждой категории
        for key, data in all_history_by_type.items():
            if data:
                ratings = [item["rating"] for item in data]
                first_rating = data[0]["rating"]
                last_rating = data[-1]["rating"]
                rating_change = last_rating - first_rating
                change_percentage = (
                    (rating_change / first_rating * 100)
                    if first_rating > 0
                    else 0
                )

                all_history_stats[key] = {
                    "total_records": len(data),
                    "rating_change": rating_change,
                    "change_percentage": change_percentage,
                    "best_rating": max(ratings),
                    "worst_rating": min(ratings),
                    "best_date": data[ratings.index(max(ratings))]["date"],
                    "worst_date": data[ratings.index(min(ratings))]["date"],
                }

    # Получаем текущие рейтинги для справки
    current_ratings = chess.models.ChessRating.objects.filter(is_active=True)

    context = {
        "timeline_data": timeline_data,
        "current_ratings": current_ratings,
        "all_history_by_type": all_history_by_type,
        "formatted_dropdown_options": formatted_dropdown_options,
        "rating_history_exists": rating_history_exists,
        "all_history_stats": all_history_stats,
        "page_title": "Прогресс рейтинга",
        "current_year": django.utils.timezone.now().year,
    }

    return django.shortcuts.render(request, "chess/timeline.html", context)


def chess_games_list(request):
    """Список особых партий в виде плитки"""

    # Фильтрация
    platform_filter = request.GET.get("platform", "")
    result_filter = request.GET.get("result", "")
    search_query = request.GET.get("search", "")

    games = chess.models.SpecialGame.objects.all()

    # Применяем фильтры
    if platform_filter:
        games = games.filter(platform=platform_filter)

    if result_filter:
        games = games.filter(result=result_filter)

    if search_query:
        games = games.filter(
            django.db.models.Q(title__icontains=search_query)
            | django.db.models.Q(description__icontains=search_query)
            | django.db.models.Q(opponent__icontains=search_query)
            | django.db.models.Q(opening__icontains=search_query),
        )

    # Сортировка
    sort_by = request.GET.get("sort", "-date_played")
    if sort_by in [
        "date_played",
        "-date_played",
        "my_rating",
        "-my_rating",
        "moves",
        "-moves",
    ]:
        games = games.order_by(sort_by)

    # Пагинация
    paginator = django.core.paginator.Paginator(games, 12)
    page_number = request.GET.get("page", 1)
    page_obj = paginator.get_page(page_number)

    # Форматируем выборы для фильтров
    def format_platform_choice(value):
        return "Lichess" if value == "lichess" else "Chess.com"

    def format_result_choice(value):
        results = {"win": "Победа", "loss": "Поражение", "draw": "Ничья"}
        return results.get(value, value)

    platform_choices = [("lichess", "Lichess"), ("chesscom", "Chess.com")]

    result_choices = [
        ("win", "Победа"),
        ("loss", "Поражение"),
        ("draw", "Ничья"),
    ]

    context = {
        "page_obj": page_obj,
        "platform_filter": platform_filter,
        "result_filter": result_filter,
        "search_query": search_query,
        "sort_by": sort_by,
        "platform_choices": platform_choices,
        "result_choices": result_choices,
        "total_games": len(games),
        "format_platform_choice": format_platform_choice,
        "format_result_choice": format_result_choice,
        "page_title": "Особые партии",
    }

    return django.shortcuts.render(request, "chess/games.html", context)


def chess_game_detail(request, slug):
    """Детальная страница особой партии"""

    game = django.shortcuts.get_object_or_404(
        chess.models.SpecialGame,
        slug=slug,
    )
    screenshots = game.screenshots.all().order_by("order")

    # Извлекаем ID Lichess игры для виджета
    lichess_id = None
    if game.platform == "lichess" and game.game_url:
        url_parts = game.game_url.split("?")[0]
        lichess_id = url_parts.split("/")[-1].strip()

    # Похожие партии
    similar_games = chess.models.SpecialGame.objects.filter(
        django.db.models.Q(opening__icontains=game.opening)
        | django.db.models.Q(opponent__icontains=game.opponent)
        | django.db.models.Q(time_control=game.time_control),
    ).exclude(pk=game.pk)[:4]

    # Форматируем данные
    def format_platform(platform):
        return "Lichess" if platform == "lichess" else "Chess.com"

    def format_time_control(time_control):
        controls = {
            "bullet": "Bullet",
            "blitz": "Blitz",
            "rapid": "Rapid",
            "classical": "Classical",
        }
        return controls.get(time_control, time_control)

    def format_result(result):
        results = {"win": "Победа", "loss": "Поражение", "draw": "Ничья"}
        return results.get(result, result)

    context = {
        "game": game,
        "screenshots": screenshots,
        "similar_games": similar_games,
        "format_platform": format_platform,
        "format_time_control": format_time_control,
        "format_result": format_result,
        "page_title": game.title,
        "lichess_id": lichess_id,  # Добавляем ID для шаблона
    }

    return django.shortcuts.render(request, "chess/game_detail.html", context)

__all__ = [
    "create_chess_rating",
    "create_chess_puzzle",
    "create_special_game",
    "create_game_screenshot",
    "create_rating_history",
    "create_user",
]

import datetime

import django.contrib.auth.models
import django.utils.text

import chess.models


def create_user(username="testuser", password="testpass123"):
    """Создание тестового пользователя"""
    return django.contrib.auth.models.User.objects.create_user(
        username=username,
        password=password,
    )


def create_chess_rating(**kwargs):
    """Создание тестового рейтинга"""
    defaults = {
        "platform": "lichess",
        "time_control": "blitz",
        "rating": 1800,
        "games_played": 100,
        "win_rate": 50.0,
        "is_active": True,
    }
    defaults.update(kwargs)

    # Для уникальности проверяем, существует ли уже такая комбинация
    if chess.models.ChessRating.objects.filter(
        platform=defaults["platform"],
        time_control=defaults["time_control"],
    ).exists():
        # Если существует, изменяем time_control для уникальности
        if defaults["time_control"] == "blitz":
            defaults["time_control"] = "rapid"
        elif defaults["time_control"] == "rapid":
            defaults["time_control"] = "bullet"
        else:
            defaults["time_control"] = "classical"

    return chess.models.ChessRating.objects.create(**defaults)


def create_chess_puzzle(**kwargs):
    """Создание тестового рейтинга в пазлах"""
    defaults = {
        "platform": "lichess",
        "puzzle_rating": 2000,
        "puzzles_solved": 500,
        "success_rate": 75.0,
    }
    defaults.update(kwargs)

    # Для уникальности проверяем platform
    if chess.models.ChessPuzzle.objects.filter(
        platform=defaults["platform"],
    ).exists():
        # Если существует, изменяем platform
        if defaults["platform"] == "lichess":
            defaults["platform"] = "chesscom"
        else:
            defaults["platform"] = "lichess"

    return chess.models.ChessPuzzle.objects.create(**defaults)


def create_special_game(**kwargs):
    """Создание тестовой особой партии"""
    defaults = {
        "title": "Тестовая партия",
        "slug": "test-game",
        "date_played": datetime.date(2023, 1, 1),
        "opponent": "TestOpponent",
        "my_rating": 1800,
        "opponent_rating": 1700,
        "result": "win",
        "platform": "lichess",
        "time_control": "blitz",
        "description": "Тестовое описание партии",
        "opening": "Итальянская партия",
    }
    defaults.update(kwargs)

    # Генерируем slug, если не предоставлен
    if "slug" not in kwargs and "title" in kwargs:
        defaults["slug"] = django.utils.text.slugify(defaults["title"])

    # Убедимся, что slug уникален
    base_slug = defaults["slug"]
    counter = 1
    while chess.models.SpecialGame.objects.filter(
        slug=defaults["slug"],
    ).exists():
        defaults["slug"] = f"{base_slug}-{counter}"
        counter += 1

    return chess.models.SpecialGame.objects.create(**defaults)


def create_game_screenshot(game, **kwargs):
    """Создание тестового скриншота для партии"""
    defaults = {
        "game": game,
        "caption": "Тестовый скриншот",
        "order": 0,
    }
    defaults.update(kwargs)
    return chess.models.GameScreenshot.objects.create(**defaults)


def create_rating_history(**kwargs):
    """Создание тестовой записи истории рейтинга"""
    defaults = {
        "platform": "lichess",
        "rating_type": "blitz",
        "rating": 1800,
        "date": datetime.date(2023, 1, 1),
        "games_played": 10,
        "win_rate": 50.0,
        "event": "Тестовый турнир",
        "event_type": "tournament",
    }
    defaults.update(kwargs)
    return chess.models.RatingHistory.objects.create(**defaults)

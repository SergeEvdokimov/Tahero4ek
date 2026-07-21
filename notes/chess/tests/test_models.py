__all__ = [
    "ChessRatingModelTests",
    "ChessPuzzleModelTests",
    "SpecialGameModelTests",
    "GameScreenshotModelTests",
    "RatingHistoryModelTests",
]

import datetime

import django.db.transaction
import django.db.utils
import django.test

import chess.models


class ChessRatingModelTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        # Используем разные time_control для каждого тестового объекта
        cls.rating1 = chess.models.ChessRating.objects.create(
            platform="lichess",
            time_control="blitz",
            rating=1800,
            games_played=100,
            win_rate=50.0,
            is_active=True,
        )

        cls.rating2 = chess.models.ChessRating.objects.create(
            platform="lichess",
            time_control="rapid",  # Другой time_control для уникальности
            rating=1700,
            games_played=80,
            win_rate=55.0,
            is_active=True,
        )

    def test_rating_creation(self):
        self.assertEqual(self.rating1.platform, "lichess")
        self.assertEqual(self.rating1.time_control, "blitz")
        self.assertEqual(self.rating1.rating, 1800)

        self.assertEqual(self.rating2.platform, "lichess")
        self.assertEqual(self.rating2.time_control, "rapid")
        self.assertEqual(self.rating2.rating, 1700)

    def test_rating_str_method(self):
        expected_str1 = "Lichess Blitz: 1800"
        self.assertEqual(str(self.rating1), expected_str1)

        expected_str2 = "Lichess Rapid: 1700"
        self.assertEqual(str(self.rating2), expected_str2)

    def test_rating_class_property(self):
        # Test different rating classes
        test_cases = [
            (2500, "grandmaster"),
            (2300, "international-master"),
            (2100, "expert"),
            (1900, "advanced"),
            (1700, "intermediate"),
            (1500, "beginner"),
        ]

        for rating_value, expected_class in test_cases:
            rating = chess.models.ChessRating.objects.create(
                platform="chesscom",  # Другая платформа
                time_control=f"test_{rating_value}",  # Уникальный time_control
                rating=rating_value,
            )
            self.assertEqual(rating.rating_class, expected_class)

    def test_unique_together_constraint(self):
        """Тест уникальности пары platform + time_control"""
        # Сначала создаем оригинальный рейтинг
        chess.models.ChessRating.objects.create(
            platform="test_platform",
            time_control="test_control",
            rating=1500,
        )

        with self.assertRaises(django.db.utils.IntegrityError):
            # Используем transaction.atomic() для изоляции операции
            with django.db.transaction.atomic():
                duplicate_rating = chess.models.ChessRating.objects.create(
                    platform="test_platform",
                    time_control="test_control",  # Та же самая пара
                    rating=1600,
                )
                duplicate_rating.save()

        # Создание с другой парой должно работать
        new_rating = chess.models.ChessRating.objects.create(
            platform="different_platform",  # Другая платформа
            time_control="test_control",
            rating=1900,
        )
        self.assertIsNotNone(new_rating.id)

        # Еще одно создание с другим time_control тоже должно работать
        another_rating = chess.models.ChessRating.objects.create(
            platform="test_platform",
            time_control="different_control",  # Другой time_control
            rating=2000,
        )
        self.assertIsNotNone(another_rating.id)

    def test_rating_update_appends_history_entry(self):
        history_before = chess.models.RatingHistory.objects.count()
        self.rating1.rating = 1850
        self.rating1.save()

        self.assertEqual(
            chess.models.RatingHistory.objects.count(),
            history_before + 1,
        )
        latest = chess.models.RatingHistory.objects.latest("created_at")
        self.assertEqual(latest.rating, 1850)
        self.assertEqual(latest.rating_type, "blitz")
        self.assertEqual(latest.event_type, "practice")

    def test_two_rating_updates_create_two_history_entries(self):
        self.rating1.rating = 1850
        self.rating1.save()
        self.rating1.rating = 1900
        self.rating1.save()

        self.assertEqual(
            chess.models.RatingHistory.objects.filter(
                platform="lichess",
                rating_type="blitz",
            ).count(),
            2,
        )


class ChessPuzzleModelTests(django.test.TestCase):
    def test_puzzle_creation(self):
        puzzle = chess.models.ChessPuzzle.objects.create(
            platform="lichess",
            puzzle_rating=2000,
            puzzles_solved=500,
            success_rate=75.0,
        )

        self.assertEqual(puzzle.platform, "lichess")
        self.assertEqual(puzzle.puzzle_rating, 2000)
        self.assertEqual(puzzle.puzzles_solved, 500)
        self.assertEqual(puzzle.success_rate, 75.0)

    def test_puzzle_str_method(self):
        puzzle = chess.models.ChessPuzzle.objects.create(
            platform="lichess",
            puzzle_rating=2000,
        )
        expected_str = "Lichess Пазлы: 2000"
        self.assertEqual(str(puzzle), expected_str)


class SpecialGameModelTests(django.test.TestCase):
    def test_game_creation(self):
        game = chess.models.SpecialGame.objects.create(
            title="Тестовая партия",
            slug="test-game",
            date_played=datetime.date(2023, 1, 1),
            opponent="TestOpponent",
            my_rating=1800,
            opponent_rating=1700,
            result="win",
            platform="lichess",
            time_control="blitz",
            description="Тестовое описание партии",
            opening="Итальянская партия",
        )

        self.assertEqual(game.title, "Тестовая партия")
        self.assertEqual(game.slug, "test-game")
        self.assertEqual(game.opponent, "TestOpponent")
        self.assertEqual(game.result, "win")
        self.assertEqual(game.platform, "lichess")

    def test_result_color_property(self):
        game = chess.models.SpecialGame.objects.create(
            title="Test Game",
            slug="test-game",
            date_played=datetime.date(2023, 1, 1),
            opponent="Test",
            result="win",
            platform="lichess",
            time_control="blitz",
        )

        game.result = "win"
        self.assertEqual(game.result_color, "success")

        game.result = "loss"
        self.assertEqual(game.result_color, "danger")

        game.result = "draw"
        self.assertEqual(game.result_color, "warning")

    def test_short_description_property(self):
        # Test with short description
        short_desc = "Короткое описание"
        game = chess.models.SpecialGame.objects.create(
            title="Test",
            slug="test",
            date_played=datetime.date(2023, 1, 1),
            opponent="Test",
            result="win",
            platform="lichess",
            time_control="blitz",
            description=short_desc,
        )
        self.assertEqual(game.short_description, short_desc)

        # Test with long description
        long_desc = "Очень длинное описание " * 10
        game.description = long_desc
        game.save()
        self.assertTrue(len(game.short_description) <= 150)
        self.assertTrue(game.short_description.endswith("..."))


class GameScreenshotModelTests(django.test.TestCase):
    def test_screenshot_creation(self):
        game = chess.models.SpecialGame.objects.create(
            title="Тестовая партия",
            slug="test-game",
            date_played=datetime.date(2023, 1, 1),
            opponent="TestOpponent",
            result="win",
            platform="lichess",
            time_control="blitz",
        )

        screenshot = chess.models.GameScreenshot.objects.create(
            game=game,
            caption="Тестовый скриншот",
            order=1,
        )

        self.assertEqual(screenshot.game, game)
        self.assertEqual(screenshot.caption, "Тестовый скриншот")
        self.assertEqual(screenshot.order, 1)

    def test_screenshot_str_method(self):
        game = chess.models.SpecialGame.objects.create(
            title="Тестовая партия",
            slug="test-game",
            date_played=datetime.date(2023, 1, 1),
            opponent="Test",
            result="win",
            platform="lichess",
            time_control="blitz",
        )

        screenshot = chess.models.GameScreenshot.objects.create(
            game=game,
            caption="Тестовый скриншот",
        )

        expected_str = f"Скриншот для {game.title}"
        self.assertEqual(str(screenshot), expected_str)


class RatingHistoryModelTests(django.test.TestCase):
    def test_history_creation(self):
        history = chess.models.RatingHistory.objects.create(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2023, 1, 1),
            games_played=10,
            win_rate=50.0,
            event="Тестовый турнир",
            event_type="tournament",
        )

        self.assertEqual(history.platform, "lichess")
        self.assertEqual(history.rating_type, "blitz")
        self.assertEqual(history.rating, 1800)
        self.assertEqual(history.date, datetime.date(2023, 1, 1))
        self.assertEqual(history.event, "Тестовый турнир")

    def test_history_str_method(self):
        history = chess.models.RatingHistory.objects.create(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2023, 1, 1),
        )

        expected_str = "Lichess Blitz: 1800 (2023-01-01)"
        self.assertEqual(str(history), expected_str)

    def test_get_type_display_property(self):
        history = chess.models.RatingHistory.objects.create(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2023, 1, 1),
            event_type="tournament",
        )

        self.assertEqual(history.get_type_display, "Турнир")

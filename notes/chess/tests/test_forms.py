__all__ = [
    "SpecialGameFormTests",
    "GameScreenshotFormTests",
    "ChessRatingFormTests",
    "ChessPuzzleFormTests",
    "RatingHistoryFormTests",
    "FormValidationTests",
]

import datetime
import pathlib

import django.core.files.uploadedfile
import django.test

import chess.forms
import chess.models


class SpecialGameFormTests(django.test.TestCase):
    def test_valid_special_game_form(self):
        """Тест валидной формы для создания партии"""
        form_data = {
            "title": "Тестовая партия на Lichess",
            "slug": "test-game-lichess",
            "date_played": "2023-01-15",
            "opponent": "TestOpponent",
            "opponent_rating": 1700,
            "my_rating": 1800,
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "description": "Отличная партия с красивой комбинацией",
            "opening": "Сицилианская защита",
            "moves": 35,
            "my_accuracy": 85.5,
            "opponent_accuracy": 72.3,
            "is_featured": False,
            "show_on_home": True,
            "order": 1,
        }

        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertTrue(form.is_valid())

        # Проверяем сохранение формы
        game = form.save()
        self.assertEqual(game.title, "Тестовая партия на Lichess")
        self.assertEqual(game.slug, "test-game-lichess")
        self.assertEqual(game.opponent, "TestOpponent")
        self.assertEqual(game.result, "win")
        self.assertEqual(game.platform, "lichess")

    def test_special_game_form_with_pgn(self):
        """Тест формы с PGN записью"""
        pgn_content = """[Event "Live Chess"]
[Site "Chess.com"]
[Date "2023.01.15"]
[Round "-"]
[White "testplayer"]
[Black "testopponent"]
[Result "1-0"]
[TimeControl "180+2"]

1. e4 e5 2. Nf3 Nc6 3. Bb5 a6 4. Ba4 Nf6 5. O-O Be7 6. Re1 b5 7. Bb3 d6
8. c3 O-O 9. h3 Na5 10. Bc2 c5 11. d4 Qc7 12. Nbd2 cxd4 13. cxd4 Nc6
14. Nf1 Bd7 15. Ne3 Rac8 16. Bd3 exd4 17. Nxd4 Nxd4 18. Qxd4 Bc6
19. e5 dxe5 20. Rxe5 Bf6 21. Re1 Bxb2 22. Rb1 Bf6 23. Bg5 Be7
24. Qe3 h6 25. Bxf6 Bxf6 26. Rbd1 Qb7 27. Qd4 Re8 28. Rxe8+ Rxe8
29. Qxa7 Qxa7 30. Bxa7 Ra8 31. Bf2 Kf8 32. a3 Ke7 33. Rd3 Kd6 34. g4 g5
35. h4 h5 36. gxh5 Rxh5 37. hxg5 Rxh1+ 38. Kxh1 Bxg5 39. Kg2 Ke5 40. Rd8 f6
41. a4 bxa4 42. Bxa4 Kf4 43. Bc2+ Kg4 44. Bxf5+ Kxf5 45. Rf8+ Kg6 46. Rg8+ Kf7
47. Rg5 Bd2 48. f4 Bc3 49. Rd5 Ba1 50. Kf3 Bb2 51. Ke4 Bc1 52. Kd4 Bxf4
53. Rd7+ Kf6 54. Rd6+ Kf7 55. Rxf6+ Kxf6 56. Kc5 Ke5 57. Kb6 Kd6 58. Kxb5 Kc7
59. Kc5 1-0"""

        form_data = {
            "title": "PGN Test Game",
            "slug": "pgn-test-game",
            "date_played": "2023-01-15",
            "opponent": "PGNOpponent",
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "pgn": pgn_content,
            "order": 0,
        }

        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertTrue(form.is_valid())

        game = form.save()
        self.assertIn("Live Chess", game.pgn)
        self.assertIn("1. e4 e5", game.pgn)

    def test_special_game_form_with_image(self):
        """Тест формы с загрузкой изображения"""
        current_file = pathlib.Path(__file__)
        test_image_path = current_file.parent / "test.png"
        with test_image_path.open("rb") as f:
            image_content = f.read()

        form_data = {
            "title": "Game with Image",
            "slug": "game-with-image",
            "date_played": "2023-01-15",
            "opponent": "ImageOpponent",
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "order": 0,
        }

        file_data = {
            "main_image": django.core.files.uploadedfile.SimpleUploadedFile(
                name="test_image.png",
                content=image_content,
                content_type="image/png",
            ),
        }

        form = chess.forms.SpecialGameForm(data=form_data, files=file_data)
        self.assertTrue(form.is_valid())

        game = form.save()
        self.assertTrue(game.main_image)

    def test_special_game_form_required_fields(self):
        """Тест обязательных полей формы"""
        form_data = {}  # Пустая форма
        form = chess.forms.SpecialGameForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)
        self.assertIn("date_played", form.errors)
        self.assertIn("opponent", form.errors)
        self.assertIn("result", form.errors)
        self.assertIn("platform", form.errors)
        self.assertIn("time_control", form.errors)


class GameScreenshotFormTests(django.test.TestCase):
    def setUp(self):
        # Создаем тестовую партию для скриншотов
        self.game = chess.models.SpecialGame.objects.create(
            title="Test Game for Screenshots",
            slug="test-game-screenshots",
            date_played=datetime.date(2023, 1, 1),
            opponent="ScreenshotOpponent",
            result="win",
            platform="lichess",
            time_control="blitz",
        )

    def test_valid_game_screenshot_form(self):
        """Тест валидной формы для скриншота"""
        current_file = pathlib.Path(__file__)
        test_image_path = current_file.parent / "test.png"
        with test_image_path.open("rb") as f:
            image_content = f.read()

        form_data = {
            "caption": "Красивая комбинация",
            "order": 2,
        }

        file_data = {
            "image": django.core.files.uploadedfile.SimpleUploadedFile(
                name="test.png",
                content=image_content,
                content_type="image/png",
            ),
        }

        form = chess.forms.GameScreenshotForm(data=form_data, files=file_data)
        self.assertTrue(form.is_valid())

        screenshot = form.save(commit=False)
        screenshot.game = self.game
        screenshot.save()

        self.assertEqual(screenshot.caption, "Красивая комбинация")
        self.assertEqual(screenshot.order, 2)
        self.assertTrue(screenshot.image)

    def test_game_screenshot_form_without_caption(self):
        current_file = pathlib.Path(__file__)
        test_image_path = current_file.parent / "test.png"
        with test_image_path.open("rb") as f:
            image_content = f.read()

        form_data = {"order": 1}
        file_data = {
            "image": django.core.files.uploadedfile.SimpleUploadedFile(
                name="test.png",
                content=image_content,
                content_type="image/png",
            ),
        }

        form = chess.forms.GameScreenshotForm(
            data=form_data,
            files=file_data,
        )
        self.assertTrue(form.is_valid())

    def test_game_screenshot_form_required_fields(self):
        """Тест обязательных полей формы скриншота"""
        form_data = {}  # Пустая форма
        form = chess.forms.GameScreenshotForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("image", form.errors)


class ChessRatingFormTests(django.test.TestCase):
    def setUp(self):
        # Создаем тестовый рейтинг для редактирования
        # Используем уникальную пару platform/time_control
        self.rating = chess.models.ChessRating.objects.create(
            platform="lichess",
            time_control="blitz",
            rating=1800,
            games_played=100,
            win_rate=50.0,
            is_active=True,
        )

        # Создаем еще один рейтинг с другой парой для тестов
        self.rating2 = chess.models.ChessRating.objects.create(
            platform="chesscom",
            time_control="rapid",
            rating=1700,
            games_played=80,
            win_rate=55.0,
            is_active=True,
        )

    def test_valid_chess_rating_form(self):
        """Тест валидной формы для обновления рейтинга"""
        form_data = {
            "rating": 1850,
            "peak_rating": 1900,
            "games_played": 120,
            "win_rate": 52.5,
            "is_active": True,
        }

        form = chess.forms.ChessRatingForm(
            data=form_data,
            instance=self.rating,
        )
        self.assertTrue(form.is_valid())

        updated_rating = form.save()
        self.assertEqual(updated_rating.rating, 1850)
        self.assertEqual(updated_rating.peak_rating, 1900)
        self.assertEqual(updated_rating.games_played, 120)
        self.assertEqual(updated_rating.win_rate, 52.5)
        self.assertTrue(updated_rating.is_active)
        self.assertEqual(
            chess.models.RatingHistory.objects.filter(
                platform="lichess",
                rating_type="blitz",
            ).count(),
            1,
        )

    def test_chess_rating_form_validation_ranges(self):
        """Тест валидации диапазонов значений"""
        # Слишком высокий рейтинг
        form_data = {
            "rating": 4000,  # Максимум 3500
            "games_played": 100,
            "win_rate": 50.0,
            "is_active": True,
        }

        form = chess.forms.ChessRatingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_chess_rating_form_win_rate_validation(self):
        """Тест валидации процента побед"""
        # Процент побед больше 100
        form_data = {
            "rating": 1800,
            "games_played": 100,
            "win_rate": 150.0,  # Должно быть ≤ 100
            "is_active": True,
        }

        form = chess.forms.ChessRatingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("win_rate", form.errors)

        # Отрицательный процент побед
        form_data["win_rate"] = -10.0
        form = chess.forms.ChessRatingForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("win_rate", form.errors)

    def test_chess_rating_form_required_fields(self):
        """Тест обязательных полей формы рейтинга"""
        form_data = {}  # Пустая форма
        form = chess.forms.ChessRatingForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)


class ChessPuzzleFormTests(django.test.TestCase):
    def setUp(self):
        # Создаем тестовый рейтинг в пазлах
        self.puzzle = chess.models.ChessPuzzle.objects.create(
            platform="lichess",
            puzzle_rating=2000,
            puzzles_solved=500,
            success_rate=75.0,
        )

    def test_valid_chess_puzzle_form(self):
        """Тест валидной формы для рейтинга в пазлах"""
        form_data = {
            "platform": "chesscom",
            "puzzle_rating": 2100,
            "peak_puzzle_rating": 2200,
            "puzzles_solved": 600,
            "success_rate": 78.5,
        }

        form = chess.forms.ChessPuzzleForm(
            data=form_data,
            instance=self.puzzle,
        )
        self.assertTrue(form.is_valid())

        updated_puzzle = form.save()
        self.assertEqual(updated_puzzle.platform, "chesscom")
        self.assertEqual(updated_puzzle.puzzle_rating, 2100)
        self.assertEqual(updated_puzzle.peak_puzzle_rating, 2200)
        self.assertEqual(updated_puzzle.puzzles_solved, 600)
        self.assertEqual(updated_puzzle.success_rate, 78.5)

    def test_chess_puzzle_form_create_new(self):
        """Тест создания нового рейтинга в пазлах"""
        form_data = {
            "platform": "chesscom",
            "puzzle_rating": 2300,
            "puzzles_solved": 300,
            "success_rate": 80.0,
        }

        form = chess.forms.ChessPuzzleForm(data=form_data)
        self.assertTrue(form.is_valid())

        puzzle = form.save()
        self.assertEqual(puzzle.platform, "chesscom")
        self.assertEqual(puzzle.puzzle_rating, 2300)
        self.assertEqual(puzzle.puzzles_solved, 300)
        self.assertEqual(puzzle.success_rate, 80.0)

    def test_chess_puzzle_form_validation_ranges(self):
        """Тест валидации диапазонов значений"""
        # Слишком высокий рейтинг пазлов
        form_data = {
            "platform": "lichess",
            "puzzle_rating": 4000,  # Максимум 3500
            "puzzles_solved": 100,
            "success_rate": 50.0,
        }

        form = chess.forms.ChessPuzzleForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("puzzle_rating", form.errors)

    def test_chess_puzzle_form_success_rate_validation(self):
        """Тест валидации процента успеха"""
        # Процент успеха больше 100
        form_data = {
            "platform": "lichess",
            "puzzle_rating": 2000,
            "puzzles_solved": 100,
            "success_rate": 150.0,  # Должно быть ≤ 100
        }

        form = chess.forms.ChessPuzzleForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("success_rate", form.errors)

    def test_chess_puzzle_form_required_fields(self):
        """Тест обязательных полей формы рейтинга пазлов"""
        form_data = {}  # Пустая форма
        form = chess.forms.ChessPuzzleForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("platform", form.errors)
        self.assertIn("puzzle_rating", form.errors)


class RatingHistoryFormTests(django.test.TestCase):
    def setUp(self):
        # Создаем тестовую запись истории рейтинга
        self.history = chess.models.RatingHistory.objects.create(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2023, 1, 1),
            games_played=10,
            win_rate=50.0,
            event="Тестовый турнир",
            event_type="tournament",
            notes="Тестовые заметки",
        )

    def test_valid_rating_history_form(self):
        """Тест валидной формы для истории рейтинга"""
        form_data = {
            "platform": "chesscom",
            "rating_type": "rapid",
            "rating": 1700,
            "date": "2023-02-15",
            "games_played": 15,
            "win_rate": 45.5,
            "event": "Быстрый турнир",
            "event_type": "tournament",
            "notes": "Обновленные заметки",
        }

        form = chess.forms.RatingHistoryForm(
            data=form_data,
            instance=self.history,
        )
        self.assertTrue(form.is_valid())

        updated_history = form.save()
        self.assertEqual(updated_history.platform, "chesscom")
        self.assertEqual(updated_history.rating_type, "rapid")
        self.assertEqual(updated_history.rating, 1700)
        self.assertEqual(updated_history.date, datetime.date(2023, 2, 15))
        self.assertEqual(updated_history.games_played, 15)
        self.assertEqual(updated_history.win_rate, 45.5)
        self.assertEqual(updated_history.event, "Быстрый турнир")
        self.assertEqual(updated_history.notes, "Обновленные заметки")

    def test_rating_history_form_create_new(self):
        """Тест создания новой записи истории рейтинга"""
        form_data = {
            "platform": "lichess",
            "rating_type": "bullet",
            "rating": 1900,
            "date": "2023-03-20",
            "games_played": 20,
            "win_rate": 60.0,
            "event": "Быстрые партии",
            "event_type": "practice",
            "notes": "Новая запись",
        }

        form = chess.forms.RatingHistoryForm(data=form_data)
        self.assertTrue(form.is_valid())

        history = form.save()
        self.assertEqual(history.platform, "lichess")
        self.assertEqual(history.rating_type, "bullet")
        self.assertEqual(history.rating, 1900)
        self.assertEqual(history.date, datetime.date(2023, 3, 20))
        self.assertEqual(history.event, "Быстрые партии")
        self.assertEqual(history.event_type, "practice")

    def test_rating_history_form_without_optional_fields(self):
        """Тест формы без необязательных полей"""
        form_data = {
            "platform": "lichess",
            "rating_type": "blitz",
            "rating": 1800,
            "date": "2023-01-01",
            "games_played": 0,
            "order": 0,
            "event_type": "practice",
        }

        form = chess.forms.RatingHistoryForm(data=form_data)
        for field, errors in form.errors.items():
            print(f"  {field}: {errors}")

        self.assertTrue(form.is_valid())

        history = form.save()
        self.assertEqual(history.platform, "lichess")
        self.assertEqual(history.rating, 1800)
        self.assertFalse(history.event)  # Пустая строка
        self.assertEqual(
            history.event_type,
            "practice",
        )  # Значение по умолчанию

    def test_rating_history_form_validation_ranges(self):
        """Тест валидации диапазонов значений"""
        # Слишком высокий рейтинг
        form_data = {
            "platform": "lichess",
            "rating_type": "blitz",
            "rating": 4000,  # Максимум 3500
            "date": "2023-01-01",
            "games_played": 10,
        }

        form = chess.forms.RatingHistoryForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("rating", form.errors)

    def test_rating_history_form_required_fields(self):
        """Тест обязательных полей формы истории рейтинга"""
        form_data = {}  # Пустая форма
        form = chess.forms.RatingHistoryForm(data=form_data)

        self.assertFalse(form.is_valid())
        self.assertIn("platform", form.errors)
        self.assertIn("rating_type", form.errors)
        self.assertIn("rating", form.errors)
        self.assertIn("date", form.errors)


class FormValidationTests(django.test.TestCase):
    """Дополнительные тесты валидации форм"""

    def test_special_game_form_date_validation(self):
        """Тест валидации даты партии"""
        # Будущая дата
        form_data = {
            "title": "Future Game",
            "slug": "future-game",
            "date_played": "2030-01-01",  # Будущая дата
            "opponent": "FutureOpponent",
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "order": 0,
        }

        form = chess.forms.SpecialGameForm(data=form_data)
        # Форма должна быть валидной, так как будущие даты разрешены
        self.assertTrue(form.is_valid())

        # Неверный формат даты
        form_data["date_played"] = "не-дата"
        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("date_played", form.errors)

    def test_accuracy_validation(self):
        """Тест валидации точности"""
        form_data = {
            "title": "Accuracy Test Game",
            "slug": "accuracy-test",
            "date_played": "2023-01-01",
            "opponent": "AccuracyOpponent",
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "my_accuracy": 150.0,  # > 100
            "opponent_accuracy": -10.0,  # < 0
            "order": 0,
        }

        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertFalse(form.is_valid())
        self.assertIn("my_accuracy", form.errors)
        self.assertIn("opponent_accuracy", form.errors)

        # Корректные значения
        form_data["my_accuracy"] = 85.5
        form_data["opponent_accuracy"] = 72.3
        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertTrue(form.is_valid())

    def test_slug_uniqueness(self):
        """Тест уникальности slug"""
        # Создаем партию с уникальным slug
        chess.models.SpecialGame.objects.create(
            title="Existing Game",
            slug="existing-game",
            date_played=datetime.date(2023, 1, 1),
            opponent="Opponent",
            result="win",
            platform="lichess",
            time_control="blitz",
        )

        # Пытаемся создать партию с таким же slug
        form_data = {
            "title": "Duplicate Slug Game",
            "slug": "existing-game",  # Такой же slug
            "date_played": "2023-01-01",
            "opponent": "AnotherOpponent",
            "result": "win",
            "platform": "lichess",
            "time_control": "blitz",
            "order": 0,
        }

        form = chess.forms.SpecialGameForm(data=form_data)
        self.assertFalse(form.is_valid())

    def test_form_help_texts(self):
        """Тест текстов подсказок в формах"""
        form = chess.forms.SpecialGameForm()

        self.assertIn(
            "Уникальный идентификатор для URL",
            form.fields["slug"].help_text,
        )
        self.assertIn(
            "PGN запись партии в стандартном формате",
            form.fields["pgn"].help_text,
        )

__all__ = [
    "ChessRatingHistoryBranchTests",
    "SpecialGameExtraModelTests",
]

import datetime
from unittest import mock

import django.test

import chess.models
import chess.tests.factories as factories


class ChessRatingHistoryBranchTests(django.test.TestCase):
    def test_append_rating_history_decrease_and_flat(self):
        rating = factories.create_chess_rating(
            platform="lichess",
            time_control="blitz",
            rating=1800,
        )
        down = rating.append_rating_history(1850)
        self.assertIn("Падение", down.event)
        self.assertEqual(down.event_type, "practice")

        flat = rating.append_rating_history(1800)
        self.assertEqual(flat.event, "Обновление рейтинга")

    def test_append_rating_history_milestone(self):
        rating = factories.create_chess_rating(
            platform="chesscom",
            time_control="rapid",
            rating=2100,
        )
        entry = rating.append_rating_history(2050)
        self.assertEqual(entry.event_type, "milestone")
        self.assertIn("2100", entry.notes)

    def test_save_skips_history_when_old_row_missing(self):
        rating = factories.create_chess_rating(
            platform="lichess",
            time_control="bullet",
            rating=1500,
        )
        rating.rating = 1510
        with mock.patch.object(
            chess.models.ChessRating.objects,
            "get",
            side_effect=chess.models.ChessRating.DoesNotExist,
        ):

            rating.save()

        self.assertFalse(
            chess.models.RatingHistory.objects.filter(
                platform="lichess",
                rating_type="bullet",
                rating=1510,
            ).exists(),
        )


class SpecialGameExtraModelTests(django.test.TestCase):
    def test_str_and_slug_fallbacks(self):
        game = chess.models.SpecialGame(
            title="",
            slug="",
            date_played=datetime.date(2024, 1, 1),
            opponent="X",
            result="win",
            platform="lichess",
            time_control="blitz",
            lichess_id="abcdefgh",
        )
        game.save()
        self.assertEqual(game.title, "Партия vs X (победа)")
        self.assertTrue(game.slug)
        self.assertEqual(str(game), game.title)
        self.assertEqual(game.short_description, "")
        self.assertEqual(game.result_color, "success")

        game.result = "odd"
        self.assertEqual(game.result_color, "secondary")

    def test_default_game_title_uses_opening(self):
        self.assertEqual(
            chess.models.default_game_title(
                opponent="kire1234",
                opening="French Defense",
                result="win",
            ),
            "French Defense vs kire1234 (победа)",
        )

    def test_game_screenshot_path_legacy_helper(self):
        path = chess.models.game_screenshot_path(None, "board.png")
        self.assertEqual(path, "chess/games/screenshots/board.png")

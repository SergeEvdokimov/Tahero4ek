__all__ = ["ChessViewsTests", "SpecialGamesViewsTests"]

import datetime

import django.contrib.auth.models
import django.test
import django.urls

import chess.models
import chess.tests.factories


class ChessViewsTests(django.test.TestCase):
    def setUp(self):
        # Create test data
        self.user = django.contrib.auth.models.User.objects.create_user(
            username="testuser",
            password="testpass123",
        )

        # Create ratings with unique platform/time_control pairs
        self.rating1 = chess.tests.factories.create_chess_rating(
            platform="lichess",
            time_control="blitz",
            rating=1800,
        )

        self.rating2 = chess.tests.factories.create_chess_rating(
            platform="chesscom",  # Другая платформа
            time_control="rapid",  # И другой time_control
            rating=1700,
        )

        # Create puzzle
        self.puzzle = chess.tests.factories.create_chess_puzzle(
            platform="lichess",
            puzzle_rating=2000,
        )

        # Create featured game
        self.featured_game = chess.tests.factories.create_special_game(
            title="Featured Game",
            show_on_home=True,
        )

    def test_chess_home_view(self):
        response = self.client.get(django.urls.reverse("chess:home"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chess/home.html")

        # Check context data
        self.assertIn("lichess_ratings", response.context)
        self.assertIn("chesscom_ratings", response.context)
        self.assertIn("puzzles", response.context)
        self.assertIn("featured_games", response.context)
        self.assertIn("total_games", response.context)

        # Check featured games
        self.assertIn(self.featured_game, response.context["featured_games"])

    def test_chess_timeline_view(self):
        # Create rating history
        chess.tests.factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2023, 1, 1),
        )

        response = self.client.get(django.urls.reverse("chess:timeline"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chess/timeline.html")

        # Check context data
        self.assertIn("timeline_data", response.context)
        self.assertIn("all_history_by_type", response.context)
        self.assertIn("rating_history_exists", response.context)

        # Should have history data
        self.assertTrue(response.context["rating_history_exists"])

    def test_chess_timeline_view_no_history(self):
        # Delete all history
        chess.models.RatingHistory.objects.all().delete()

        response = self.client.get(django.urls.reverse("chess:timeline"))

        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["rating_history_exists"])


class SpecialGamesViewsTests(django.test.TestCase):
    def setUp(self):
        self.user = django.contrib.auth.models.User.objects.create_user(
            username="testuser",
            password="testpass123",
        )

        # Create test games
        self.game1 = chess.tests.factories.create_special_game(
            title="Game 1",
            platform="lichess",
            result="win",
        )

        self.game2 = chess.tests.factories.create_special_game(
            title="Game 2",
            platform="chesscom",
            result="loss",
        )

    def test_games_list_view(self):
        response = self.client.get(django.urls.reverse("chess:games_list"))

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chess/games.html")

        # Check pagination
        self.assertIn("page_obj", response.context)
        self.assertEqual(response.context["page_obj"].paginator.count, 2)

    def test_games_list_view_with_filters(self):
        # Test platform filter
        response = self.client.get(
            django.urls.reverse("chess:games_list") + "?platform=lichess",
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

        # Test result filter
        response = self.client.get(
            django.urls.reverse("chess:games_list") + "?result=win",
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

        # Test search
        response = self.client.get(
            django.urls.reverse("chess:games_list") + "?search=Game 1",
        )
        self.assertEqual(response.context["page_obj"].paginator.count, 1)

    def test_game_detail_view(self):
        response = self.client.get(
            django.urls.reverse("chess:game_detail", args=[self.game1.slug]),
        )

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "chess/game_detail.html")
        self.assertEqual(response.context["game"], self.game1)

    def test_game_detail_view_not_found(self):
        response = self.client.get(
            django.urls.reverse(
                "chess:game_detail",
                args=["non-existent-slug"],
            ),
        )
        self.assertEqual(response.status_code, 404)

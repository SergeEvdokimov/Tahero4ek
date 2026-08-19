__all__ = ["ChessGamesArchiveFilterTests"]

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

import chess.tests.factories as chess_factories


class ChessGamesArchiveFilterTests(TestCase):
    def setUp(self):
        cache.clear()
        chess_factories.create_special_game(
            title="Blitz Win",
            slug="blitz-win",
            platform="lichess",
            time_control="blitz",
            result="win",
            opponent="Alice",
        )
        chess_factories.create_special_game(
            title="Rapid Loss",
            slug="rapid-loss",
            platform="chesscom",
            time_control="rapid",
            result="loss",
            opponent="Bob",
        )

    def test_filter_by_platform_and_time_control(self):
        response = self.client.get(
            reverse("api:chess-games"),
            {"platform": "lichess", "time_control": "blitz"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["slug"], "blitz-win")
        self.assertEqual(payload["filters"]["platform"], "lichess")
        self.assertEqual(payload["filters"]["time_control"], "blitz")

    def test_invalid_sort_falls_back_to_date_played(self):
        response = self.client.get(
            reverse("api:chess-games"),
            {"sort": "not-a-sort"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["filters"]["sort"], "-date_played")

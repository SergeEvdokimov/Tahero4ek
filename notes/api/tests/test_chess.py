__all__ = ["ChessApiTests"]

import datetime

from django.core.cache import cache
from django.test import TestCase
from django.urls import reverse

import chess.cache
import chess.tests.factories as chess_factories


class ChessApiTests(TestCase):
    def setUp(self):
        cache.clear()

    def test_chess_home_payload(self):
        chess_factories.create_chess_rating(
            platform="lichess",
            time_control="blitz",
            rating=1900,
            games_played=120,
        )
        chess_factories.create_chess_puzzle(platform="lichess")
        chess_factories.create_special_game(
            title="Home game",
            slug="home-game",
            show_on_home=True,
            result="win",
        )

        response = self.client.get(reverse("api:chess-home"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["stats"]["total_games"], 120)
        self.assertEqual(len(payload["lichess_ratings"]), 1)
        self.assertEqual(payload["lichess_ratings"][0]["rating"], 1900)
        self.assertEqual(len(payload["featured_games"]), 1)
        self.assertEqual(payload["featured_games"][0]["slug"], "home-game")

    def test_chess_timeline_series(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1850,
            date=datetime.date(2024, 2, 1),
        )

        response = self.client.get(reverse("api:chess-timeline"))

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["rating_history_exists"])
        self.assertIn("lichess_blitz", payload["series"])
        self.assertEqual(
            payload["series"]["lichess_blitz"]["stats"]["rating_change"],
            50,
        )
        points = payload["series"]["lichess_blitz"]["points"]
        self.assertEqual(points[0]["delta"], None)
        self.assertEqual(points[1]["delta"], 50)
        self.assertEqual(payload["timeline_data"][0]["delta"], None)
        self.assertEqual(payload["timeline_data"][1]["delta"], 50)

    def test_chess_timeline_events_pagination(self):
        for index, day in enumerate(range(1, 8)):
            chess_factories.create_rating_history(
                platform="lichess",
                rating_type="blitz",
                rating=1800 + index * 10,
                date=datetime.date(2024, 1, day),
            )

        chess_factories.create_rating_history(
            platform="chesscom",
            rating_type="blitz",
            rating=2000,
            date=datetime.date(2024, 1, 15),
        )

        page1 = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 1},
        )
        self.assertEqual(page1.status_code, 200)
        payload1 = page1.json()
        self.assertEqual(payload1["count"], 7)
        self.assertEqual(payload1["page"], 1)
        self.assertEqual(payload1["page_size"], 5)
        self.assertEqual(payload1["num_pages"], 2)
        self.assertEqual(payload1["filters"]["series"], "lichess_blitz")
        self.assertEqual(payload1["filters"]["platform"], "lichess")
        self.assertEqual(payload1["filters"]["rating_type"], "blitz")
        self.assertEqual(len(payload1["results"]), 5)
        self.assertEqual(
            [row["rating"] for row in payload1["results"]],
            [1860, 1850, 1840, 1830, 1820],
        )
        self.assertEqual(
            [row["delta"] for row in payload1["results"]],
            [10, 10, 10, 10, 10],
        )

        page2 = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 2},
        )
        self.assertEqual(page2.status_code, 200)
        payload2 = page2.json()
        self.assertEqual(payload2["page"], 2)
        self.assertEqual(len(payload2["results"]), 2)
        self.assertEqual(
            [row["rating"] for row in payload2["results"]],
            [1810, 1800],
        )
        self.assertEqual(payload2["results"][0]["delta"], 10)
        self.assertIsNone(payload2["results"][1]["delta"])

    def test_chess_games_list_filters_and_pagination(self):
        chess_factories.create_special_game(
            title="Win game",
            slug="win-game",
            result="win",
            platform="lichess",
            opponent="Alice",
        )
        chess_factories.create_special_game(
            title="Loss game",
            slug="loss-game",
            result="loss",
            platform="chesscom",
            opponent="Bob",
        )

        response = self.client.get(
            reverse("api:chess-games"),
            {"result": "win", "search": "Alice"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["results"][0]["slug"], "win-game")
        self.assertEqual(payload["filters"]["result"], "win")

    def test_chess_game_detail(self):
        game = chess_factories.create_special_game(
            title="Detail game",
            slug="detail-game",
            platform="lichess",
            game_url="https://lichess.org/abcdefgh",
            description="A memorable game",
            opening="Italian",
        )

        response = self.client.get(
            reverse("api:chess-game-detail", kwargs={"slug": game.slug}),
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["slug"], "detail-game")
        self.assertEqual(payload["lichess"]["id"], "abcdefgh")
        self.assertIn("embed_url", payload["lichess"])

    def test_chess_game_detail_missing(self):
        response = self.client.get(
            reverse("api:chess-game-detail", kwargs={"slug": "missing"}),
        )
        self.assertEqual(response.status_code, 404)

    def test_timeline_cache_hit_and_invalidation(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )

        response = self.client.get(reverse("api:chess-timeline"))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(
            cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY),
        )

        cached = cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY)
        cached = {**cached, "page_title": "FROM_CACHE"}
        cache.set(
            chess.cache.CHESS_TIMELINE_CACHE_KEY,
            cached,
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

        cached_response = self.client.get(reverse("api:chess-timeline"))
        self.assertEqual(cached_response.json()["page_title"], "FROM_CACHE")

        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1850,
            date=datetime.date(2024, 2, 1),
        )
        self.assertIsNone(cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY))
        self.assertIsNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))
        self.assertIsNone(
            cache.get(chess.cache.timeline_events_cache_key("lichess_blitz")),
        )

        refreshed = self.client.get(reverse("api:chess-timeline"))
        self.assertEqual(refreshed.json()["page_title"], "Прогресс рейтинга")
        self.assertEqual(
            refreshed.json()["series"]["lichess_blitz"]["stats"][
                "rating_change"
            ],
            50,
        )

    def test_home_cache_hit_and_rating_save_invalidation(self):
        rating = chess_factories.create_chess_rating(
            platform="lichess",
            time_control="blitz",
            rating=1900,
            games_played=120,
        )

        response = self.client.get(reverse("api:chess-home"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["stats"]["total_games"], 120)
        self.assertIsNotNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))

        cached = cache.get(chess.cache.CHESS_HOME_CACHE_KEY)
        cached = {
            **cached,
            "stats": {**cached["stats"], "total_games": 1},
        }
        cache.set(
            chess.cache.CHESS_HOME_CACHE_KEY,
            cached,
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

        cached_response = self.client.get(reverse("api:chess-home"))
        self.assertEqual(cached_response.json()["stats"]["total_games"], 1)

        rating.games_played = 250
        rating.save()
        self.assertIsNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))
        self.assertIsNone(cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY))

        refreshed = self.client.get(reverse("api:chess-home"))
        self.assertEqual(refreshed.json()["stats"]["total_games"], 250)

    def test_timeline_events_page1_cache_hit_and_invalidation(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )
        events_key = chess.cache.timeline_events_cache_key("lichess_blitz")

        page1 = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 1},
        )
        self.assertEqual(page1.status_code, 200)
        self.assertIsNotNone(cache.get(events_key))

        cached = cache.get(events_key)
        cached = {
            **cached,
            "results": [
                {**cached["results"][0], "event": "FROM_CACHE"},
            ],
        }
        cache.set(events_key, cached, chess.cache.CHESS_PAYLOAD_CACHE_TTL)

        cached_response = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 1},
        )
        self.assertEqual(
            cached_response.json()["results"][0]["event"],
            "FROM_CACHE",
        )

        page2 = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 2},
        )
        self.assertEqual(page2.status_code, 200)
        # page 2 must not overwrite the page-1 cache entry
        self.assertEqual(
            cache.get(events_key)["results"][0]["event"],
            "FROM_CACHE",
        )

        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1850,
            date=datetime.date(2024, 2, 1),
        )
        self.assertIsNone(cache.get(events_key))
        self.assertIsNone(cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY))

        refreshed = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz"},
        )
        self.assertEqual(refreshed.json()["count"], 2)
        self.assertNotEqual(
            refreshed.json()["results"][0]["event"],
            "FROM_CACHE",
        )

    def test_timeline_events_filtered_platform_not_cached(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )

        response = self.client.get(
            reverse("api:chess-timeline-events"),
            {"platform": "lichess", "page": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(cache.get(chess.cache.timeline_events_cache_key("")))
        self.assertIsNone(
            cache.get(chess.cache.timeline_events_cache_key("lichess_blitz")),
        )

    def test_games_archive_default_page_cache_hit_and_invalidation(self):
        game = chess_factories.create_special_game(
            title="Archive game",
            slug="archive-game",
            result="win",
            platform="lichess",
        )

        response = self.client.get(reverse("api:chess-games"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["count"], 1)
        self.assertIsNotNone(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY),
        )

        cached = cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY)
        cached = {
            **cached,
            "results": [{**cached["results"][0], "title": "FROM_CACHE"}],
        }
        cache.set(
            chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY,
            cached,
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

        cached_response = self.client.get(reverse("api:chess-games"))
        self.assertEqual(
            cached_response.json()["results"][0]["title"],
            "FROM_CACHE",
        )

        filtered = self.client.get(
            reverse("api:chess-games"),
            {"result": "win"},
        )
        self.assertEqual(filtered.status_code, 200)
        self.assertEqual(
            filtered.json()["results"][0]["title"],
            "Archive game",
        )
        # filtered request must not replace the default-page cache
        self.assertEqual(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY)["results"][0][
                "title"
            ],
            "FROM_CACHE",
        )

        page2 = self.client.get(
            reverse("api:chess-games"),
            {"page": 2},
        )
        self.assertEqual(page2.status_code, 200)
        self.assertEqual(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY)["results"][0][
                "title"
            ],
            "FROM_CACHE",
        )

        game.title = "Updated archive game"
        game.save()
        self.assertIsNone(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY),
        )
        self.assertIsNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))

        refreshed = self.client.get(reverse("api:chess-games"))
        self.assertEqual(
            refreshed.json()["results"][0]["title"],
            "Updated archive game",
        )

    def test_games_archive_non_default_sort_not_cached(self):
        chess_factories.create_special_game(
            title="Sort game",
            slug="sort-game",
        )

        response = self.client.get(
            reverse("api:chess-games"),
            {"sort": "date_played"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY),
        )

    def test_timeline_events_page1_cached_per_series(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )
        chess_factories.create_rating_history(
            platform="chesscom",
            rating_type="blitz",
            rating=2000,
            date=datetime.date(2024, 1, 15),
        )
        lichess_key = chess.cache.timeline_events_cache_key("lichess_blitz")
        chesscom_key = chess.cache.timeline_events_cache_key("chesscom_blitz")

        lichess = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "lichess_blitz", "page": 1},
        )
        chesscom = self.client.get(
            reverse("api:chess-timeline-events"),
            {"series": "chesscom_blitz", "page": 1},
        )
        self.assertEqual(lichess.status_code, 200)
        self.assertEqual(chesscom.status_code, 200)
        self.assertIsNotNone(cache.get(lichess_key))
        self.assertIsNotNone(cache.get(chesscom_key))

        cached_lichess = cache.get(lichess_key)
        cache.set(
            lichess_key,
            {
                **cached_lichess,
                "results": [
                    {**cached_lichess["results"][0], "event": "LICHESS_CACHE"},
                ],
            },
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )
        cached_chesscom = cache.get(chesscom_key)
        cache.set(
            chesscom_key,
            {
                **cached_chesscom,
                "results": [
                    {
                        **cached_chesscom["results"][0],
                        "event": "CHESSCOM_CACHE",
                    },
                ],
            },
            chess.cache.CHESS_PAYLOAD_CACHE_TTL,
        )

        self.assertEqual(
            self.client.get(
                reverse("api:chess-timeline-events"),
                {"series": "lichess_blitz", "page": 1},
            ).json()["results"][0]["event"],
            "LICHESS_CACHE",
        )
        self.assertEqual(
            self.client.get(
                reverse("api:chess-timeline-events"),
                {"series": "chesscom_blitz", "page": 1},
            ).json()["results"][0]["event"],
            "CHESSCOM_CACHE",
        )
        # sibling series cache must stay intact
        self.assertEqual(
            cache.get(chesscom_key)["results"][0]["event"],
            "CHESSCOM_CACHE",
        )

    def test_timeline_events_rating_type_filter_not_cached(self):
        chess_factories.create_rating_history(
            platform="lichess",
            rating_type="blitz",
            rating=1800,
            date=datetime.date(2024, 1, 1),
        )

        response = self.client.get(
            reverse("api:chess-timeline-events"),
            {"rating_type": "blitz", "page": 1},
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(
            cache.get(chess.cache.timeline_events_cache_key("lichess_blitz")),
        )
        self.assertIsNone(cache.get(chess.cache.timeline_events_cache_key("")))

    def test_chess_rating_delete_invalidates_home_cache(self):
        rating = chess_factories.create_chess_rating(
            platform="lichess",
            time_control="blitz",
            rating=1900,
            games_played=120,
        )
        self.client.get(reverse("api:chess-home"))
        self.assertIsNotNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))

        rating.delete()
        self.assertIsNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))
        self.assertIsNone(cache.get(chess.cache.CHESS_TIMELINE_CACHE_KEY))

    def test_special_game_delete_invalidates_games_archive_cache(self):
        game = chess_factories.create_special_game(
            title="Delete me",
            slug="delete-me",
        )
        self.client.get(reverse("api:chess-games"))
        self.assertIsNotNone(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY),
        )

        game.delete()
        self.assertIsNone(
            cache.get(chess.cache.CHESS_GAMES_ARCHIVE_CACHE_KEY),
        )
        self.assertIsNone(cache.get(chess.cache.CHESS_HOME_CACHE_KEY))

__all__ = ["ChessURLTests"]

import django.test
import django.urls


class ChessURLTests(django.test.TestCase):
    def test_home_url_resolves(self):
        url = django.urls.reverse("chess:home")
        self.assertEqual(url, "/chess/")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_timeline_url_resolves(self):
        url = django.urls.reverse("chess:timeline")
        self.assertEqual(url, "/chess/timeline/")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_games_list_url_resolves(self):
        url = django.urls.reverse("chess:games_list")
        self.assertEqual(url, "/chess/games/")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_game_detail_url_resolves(self):
        # Need to create a game first to test detail view
        import chess.tests.factories

        chess.tests.factories.create_special_game(slug="test-game")

        url = django.urls.reverse("chess:game_detail", args=["test-game"])
        self.assertEqual(url, "/chess/games/detail/test-game/")

        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

    def test_app_name(self):
        """Тест, что app_name установлен правильно"""
        from chess import urls

        self.assertEqual(urls.app_name, "chess")

__all__ = ["ChessSecurityTests"]

import datetime

import django.core.exceptions
import django.test

import chess.models
import chess.templatetags.chess_filters


class ChessSecurityTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.client = django.test.Client(HTTP_HOST="127.0.0.1")

    def test_json_dumps_escapes_script_breakout(self):
        payload = "</script><img src=x onerror=alert(1)>"
        rendered = chess.templatetags.chess_filters.json_dumps(
            [{"event": payload}],
        )
        self.assertNotIn("</script>", rendered)
        self.assertIn("\\u003c/script\\u003e", rendered)

    def test_safe_http_url_rejects_javascript_scheme(self):
        self.assertEqual(
            chess.templatetags.chess_filters.safe_http_url(
                "javascript:alert(1)",
            ),
            "",
        )
        self.assertEqual(
            chess.templatetags.chess_filters.safe_http_url(
                "https://lichess.org/abc12345",
            ),
            "https://lichess.org/abc12345",
        )

    def test_game_detail_javascript_url_not_in_href(self):
        game = chess.models.SpecialGame(
            title="Security game",
            slug="security-game-url",
            platform="lichess",
            result="win",
            date_played=datetime.date(2020, 1, 1),
            time_control="blitz",
            opponent="test",
            game_url="javascript:alert(1)",
        )
        with self.assertRaises(django.core.exceptions.ValidationError):
            game.save()

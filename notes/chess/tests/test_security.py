__all__ = ["ChessSecurityTests"]

import datetime

import django.core.exceptions
import django.test
import django.urls

import chess.models
import chess.templatetags.chess_filters


class ChessSecurityTests(django.test.TestCase):
    @classmethod
    def setUp(cls):
        cls.client = django.test.Client(HTTP_HOST="127.0.0.1")

    def test_json_dumps_escapes_script_breakout(self):
        payload = '</script><img src=x onerror=alert(1)>'
        rendered = chess.templatetags.chess_filters.json_dumps(
            [{"event": payload}],
        )
        self.assertNotIn("</script>", rendered)
        self.assertIn("\\u003c/script\\u003e", rendered)

    def test_safe_http_url_rejects_javascript_scheme(self):
        self.assertEqual(
            chess.templatetags.chess_filters.safe_http_url("javascript:alert(1)"),
            "",
        )
        self.assertEqual(
            chess.templatetags.chess_filters.safe_http_url(
                "https://lichess.org/abc12345",
            ),
            "https://lichess.org/abc12345",
        )

    def test_timeline_stored_xss_not_rendered_as_html(self):
        payload = '</script><img src=x onerror=alert(1)>'
        history = chess.models.RatingHistory.objects.create(
            platform="lichess",
            rating_type="blitz",
            date=datetime.date(2020, 1, 1),
            rating=1500,
            event=payload,
        )
        response = self.client.get(django.urls.reverse("chess:timeline"))
        body = response.content.decode("utf-8", errors="replace")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('<img src=x onerror=alert(1)>', body)
        history.delete()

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

    def test_game_detail_safe_http_url_hidden_for_invalid_legacy_url(self):
        game = chess.models.SpecialGame.objects.create(
            title="Legacy game",
            slug="legacy-game-url",
            platform="lichess",
            result="win",
            date_played=datetime.date(2020, 1, 1),
            time_control="blitz",
            opponent="test",
            game_url="https://lichess.org/abcd1234",
        )
        chess.models.SpecialGame.objects.filter(pk=game.pk).update(
            game_url="javascript:alert(1)",
        )
        response = self.client.get(
            django.urls.reverse(
                "chess:game_detail",
                kwargs={"slug": game.slug},
            ),
        )
        body = response.content.decode("utf-8", errors="replace")

        self.assertEqual(response.status_code, 200)
        self.assertNotIn('href="javascript:alert(1)"', body)
        game.delete()

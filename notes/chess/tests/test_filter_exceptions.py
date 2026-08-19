__all__ = ["ChessFilterExceptionPathTests"]

from unittest import mock

import django.test

import chess.templatetags.chess_filters as filters


class ChessFilterExceptionPathTests(django.test.SimpleTestCase):
    def test_safe_http_url_urlparse_errors(self):
        with mock.patch(
            "chess.templatetags.chess_filters.urllib.parse.urlparse",
            side_effect=ValueError("bad"),
        ):
            self.assertEqual(filters.safe_http_url("https://example.com"), "")

    def test_get_lichess_id_exception_paths(self):
        with mock.patch(
            "chess.templatetags.chess_filters.urllib.parse.urlparse",
            side_effect=RuntimeError("boom"),
        ):
            self.assertEqual(
                filters.get_lichess_id("https://lichess.org/AbCdEfGh"),
                "",
            )

        # Empty path after parse -> ""
        self.assertEqual(filters.get_lichess_id("https://lichess.org"), "")

    def test_get_lichess_id_strip_raises(self):
        class BadStrip(str):
            def strip(self, *args, **kwargs):
                raise ValueError("bad strip")

        self.assertEqual(filters.get_lichess_id(BadStrip("x")), "")

    def test_get_lichess_id_empty_parts_after_split(self):
        class PathNoParts(str):
            def strip(self, *args, **kwargs):
                return PathNoParts("keep")

            def split(self, *args, **kwargs):
                return []

        parsed = mock.Mock()
        parsed.netloc = "lichess.org"
        parsed.path = "/abcdefgh"

        with (
            mock.patch(
                "chess.templatetags.chess_filters.urllib.parse.urlparse",
                return_value=parsed,
            ),
            mock.patch(
                "chess.templatetags.chess_filters.re.sub",
                return_value=PathNoParts("keep"),
            ),
        ):
            self.assertEqual(
                filters.get_lichess_id("https://lichess.org/abcdefgh"),
                "",
            )

    def test_get_lichess_color_exception_paths(self):
        class Bad:
            def __str__(self):
                raise ValueError("nope")

        self.assertEqual(filters.get_lichess_color(Bad()), "")

        with mock.patch(
            "chess.templatetags.chess_filters.urllib.parse.urlparse",
            side_effect=RuntimeError("boom"),
        ):
            self.assertEqual(
                filters.get_lichess_color(
                    "https://lichess.org/AbCdEfGh/white",
                ),
                "",
            )

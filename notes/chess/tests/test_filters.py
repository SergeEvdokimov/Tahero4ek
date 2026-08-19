__all__ = ["ChessFilterTests"]

import django.test

import chess.templatetags.chess_filters as filters


class ChessFilterTests(django.test.SimpleTestCase):
    def test_format_helpers(self):
        self.assertEqual(filters.format_platform("lichess"), "Lichess")
        self.assertEqual(filters.format_platform("other"), "other")
        self.assertEqual(filters.format_time_control("blitz"), "Blitz")
        self.assertEqual(filters.format_time_control("custom"), "custom")
        self.assertEqual(filters.format_result("win"), "Победа")
        self.assertEqual(filters.format_result("unknown"), "unknown")

    def test_reversed_list(self):
        self.assertEqual(filters.reversed_list([1, 2, 3]), [3, 2, 1])
        self.assertEqual(filters.reversed_list([]), [])
        self.assertIsNone(filters.reversed_list(None))

    def test_safe_http_url_edge_cases(self):
        self.assertEqual(filters.safe_http_url(""), "")
        self.assertEqual(filters.safe_http_url(None), "")
        self.assertEqual(filters.safe_http_url("ftp://example.com/a"), "")
        self.assertEqual(filters.safe_http_url("https:///nohost"), "")
        self.assertEqual(
            filters.safe_http_url("  https://example.com/x  "),
            "https://example.com/x",
        )

    def test_get_lichess_id_variants(self):
        self.assertEqual(filters.get_lichess_id(None), "")
        self.assertEqual(filters.get_lichess_id(""), "")
        self.assertEqual(filters.get_lichess_id("   "), "")
        self.assertEqual(filters.get_lichess_id("x" * 2049), "")
        self.assertEqual(
            filters.get_lichess_id("https://lichess.org/AbCdEfGh"),
            "AbCdEfGh",
        )
        self.assertEqual(
            filters.get_lichess_id("lichess.org/AbCdEfGh/black"),
            "AbCdEfGh",
        )
        # First path segment must be 8–12 alphanumeric chars
        # (then truncated to 8).
        self.assertEqual(
            filters.get_lichess_id("https://www.lichess.org/AbCdEfGh12"),
            "AbCdEfGh",
        )
        self.assertEqual(
            filters.get_lichess_id("https://www.lichess.org/AbCdEfGh12extra"),
            "",
        )
        self.assertEqual(
            filters.get_lichess_id("https://evil.com/AbCdEfGh"),
            "",
        )
        self.assertEqual(filters.get_lichess_id("https://lichess.org/"), "")
        self.assertEqual(
            filters.get_lichess_id("https://lichess.org/short"),
            "",
        )
        self.assertEqual(filters.get_lichess_id(12345), "")

    def test_get_lichess_color_variants(self):
        self.assertEqual(filters.get_lichess_color(None), "")
        self.assertEqual(filters.get_lichess_color(""), "")
        self.assertEqual(filters.get_lichess_color("x" * 2049), "")
        self.assertEqual(
            filters.get_lichess_color("https://lichess.org/AbCdEfGh/white"),
            "white",
        )
        self.assertEqual(
            filters.get_lichess_color("lichess.org/AbCdEfGh/black#15"),
            "black",
        )
        self.assertEqual(
            filters.get_lichess_color("https://lichess.org/AbCdEfGh"),
            "",
        )
        self.assertEqual(
            filters.get_lichess_color("https://evil.com/AbCdEfGh/white"),
            "",
        )
        self.assertEqual(filters.get_lichess_color("https://lichess.org/"), "")
        self.assertEqual(filters.get_lichess_color(99), "")

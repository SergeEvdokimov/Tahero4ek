__all__ = ["LichessImportParseHelperTests"]

import datetime

import django.test

import chess.lichess_import as li
import chess.models


class LichessImportParseHelperTests(django.test.SimpleTestCase):
    def test_parse_pgn_date_variants(self):
        self.assertEqual(
            li._parse_pgn_date({"UTCDate": "2026.02.22"}),
            datetime.date(2026, 2, 22),
        )
        self.assertIsNone(li._parse_pgn_date({"Date": "????.??.??"}))
        self.assertIsNone(li._parse_pgn_date({"Date": "not-a-date"}))
        self.assertIsNone(li._parse_pgn_date({}))

    def test_parse_rating_and_diff(self):
        self.assertIsNone(li._parse_rating(None))
        self.assertIsNone(li._parse_rating("?"))
        self.assertIsNone(li._parse_rating(" "))
        self.assertIsNone(li._parse_rating("abc"))
        self.assertEqual(li._parse_rating("1833"), 1833)

        self.assertIsNone(li._parse_rating_diff(None))
        self.assertIsNone(li._parse_rating_diff(""))
        self.assertIsNone(li._parse_rating_diff("x"))
        self.assertEqual(li._parse_rating_diff("+6"), 6)
        self.assertEqual(li._parse_rating_diff("-4"), -4)

    def test_infer_time_control(self):
        self.assertEqual(
            li._infer_time_control({"Event": "Rated bullet game"}),
            "bullet",
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "-"}),
            chess.models.ChessRating.TimeControl.BLITZ,
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "60+0"}),
            chess.models.ChessRating.TimeControl.BULLET,
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "300+3"}),
            chess.models.ChessRating.TimeControl.BLITZ,
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "900+10"}),
            chess.models.ChessRating.TimeControl.RAPID,
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "1800+0"}),
            chess.models.ChessRating.TimeControl.CLASSICAL,
        )
        self.assertEqual(
            li._infer_time_control({"TimeControl": "oops"}),
            chess.models.ChessRating.TimeControl.BLITZ,
        )

    def test_count_moves(self):
        self.assertIsNone(li._count_moves(""))
        self.assertIsNone(li._count_moves('[Event "x"]\n\n'))
        self.assertEqual(li._count_moves("1. e4 e5 2. Nf3 Nc6 1-0"), 2)
        # Body present but no white move-number tokens.
        self.assertIsNone(li._count_moves("e4 e5 Nf3 *"))

    def test_count_moves_int_conversion_failure(self):
        from unittest import mock

        with (
            mock.patch(
                "chess.lichess_import.re.findall",
                return_value=["1"],
            ),
            mock.patch(
                "chess.lichess_import.int",
                side_effect=ValueError("nope"),
            ),
        ):
            self.assertIsNone(li._count_moves("1. e4 e5"))

    def test_parse_lichess_paste_url_ply_fragment(self):
        parsed = li.parse_lichess_paste_url(
            "https://lichess.org/AbCdEfGh/white#12",
        )
        self.assertEqual(parsed["lichess_id"], "AbCdEfGh")
        self.assertEqual(parsed["color"], "white")
        self.assertEqual(parsed["ply"], 12)

    def test_parse_lichess_paste_url_ply_value_error(self):
        from unittest import mock

        with (
            mock.patch(
                "chess.lichess_import.chess_filters.get_lichess_id",
                return_value="AbCdEfGh",
            ),
            mock.patch(
                "chess.lichess_import.chess_filters.get_lichess_color",
                return_value="white",
            ),
            mock.patch(
                "chess.lichess_import.urllib.parse.urlparse",
                side_effect=ValueError("bad url"),
            ),
        ):
            parsed = li.parse_lichess_paste_url("https://lichess.org/AbCdEfGh")

        self.assertEqual(parsed["lichess_id"], "AbCdEfGh")
        self.assertEqual(parsed["color"], "white")
        self.assertIsNone(parsed["ply"])

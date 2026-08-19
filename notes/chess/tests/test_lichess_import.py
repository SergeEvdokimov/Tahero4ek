__all__ = [
    "LichessImportParseTests",
    "LichessFetchPgnTests",
    "LichessImportGameTests",
    "StaffLichessImportApiTests",
]

from unittest import mock
import urllib.error

from django.contrib.auth.models import User
from django.test import override_settings, TestCase
from django.urls import reverse

import chess.description_quota
import chess.lichess_import
import chess.models
import core.test_utils

_TEST_AUTH_BACKENDS = ["django.contrib.auth.backends.ModelBackend"]

SAMPLE_PGN = """[Event "Rated blitz game"]
[Site "https://lichess.org/AbCdEfGh"]
[Date "2026.02.22"]
[White "serge2k7"]
[Black "andari_061221"]
[Result "1-0"]
[WhiteElo "1833"]
[BlackElo "1826"]
[WhiteRatingDiff "+6"]
[BlackRatingDiff "-6"]
[Opening "French Defense"]
[UTCDate "2026.02.22"]

1. e4 e6 2. d4 d5 3. Nd2 c5 1-0
"""


def _pgn_with(**tag_overrides):
    tags = {
        "Event": "Rated blitz game",
        "Site": "https://lichess.org/AbCdEfGh",
        "Date": "2026.02.22",
        "White": "serge2k7",
        "Black": "andari_061221",
        "Result": "1-0",
        "WhiteElo": "1833",
        "BlackElo": "1826",
        "WhiteRatingDiff": "+6",
        "BlackRatingDiff": "-6",
        "Opening": "French Defense",
        "UTCDate": "2026.02.22",
    }
    tags.update(tag_overrides)
    header = "\n".join(f'[{key} "{value}"]' for key, value in tags.items())
    return f"{header}\n\n1. e4 e5 1-0\n"


def _mock_urlopen_bytes(payload: bytes):
    response = mock.MagicMock()
    response.read.side_effect = [payload, b""]
    response.__enter__.return_value = response
    response.__exit__.return_value = False
    return response


class LichessImportParseTests(TestCase):
    def test_builds_fields_from_pgn(self):
        fields = chess.lichess_import.build_game_fields_from_pgn(SAMPLE_PGN)
        self.assertEqual(fields["opponent"], "andari_061221")
        self.assertEqual(fields["result"], "win")
        self.assertEqual(fields["my_rating"], 1833)
        self.assertEqual(fields["opponent_rating"], 1826)
        self.assertEqual(fields["rating_delta"], 6)
        self.assertEqual(fields["time_control"], "blitz")
        self.assertEqual(fields["opening"], "French Defense")
        self.assertEqual(str(fields["date_played"]), "2026-02-22")
        self.assertEqual(fields["moves"], 3)
        self.assertEqual(fields["my_color"], "white")

    def test_black_side_loss_and_delta(self):
        pgn = SAMPLE_PGN.replace(
            '[White "serge2k7"]',
            '[White "other"]',
        ).replace(
            '[Black "andari_061221"]',
            '[Black "serge2k7"]',
        )
        fields = chess.lichess_import.build_game_fields_from_pgn(pgn)
        self.assertEqual(fields["opponent"], "other")
        self.assertEqual(fields["result"], "loss")
        self.assertEqual(fields["rating_delta"], -6)
        self.assertEqual(fields["my_color"], "black")

    def test_draw_result(self):
        fields = chess.lichess_import.build_game_fields_from_pgn(
            _pgn_with(Result="1/2-1/2"),
        )
        self.assertEqual(fields["result"], "draw")

    def test_username_not_in_game_raises(self):
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.build_game_fields_from_pgn(
                _pgn_with(White="alice", Black="bob"),
            )

        self.assertIn("не найден", ctx.exception.message.lower())

    def test_missing_players_raises(self):
        with self.assertRaises(chess.lichess_import.LichessImportError):
            chess.lichess_import.build_game_fields_from_pgn('[Event "x"]\n')

    def test_missing_date_raises(self):
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.build_game_fields_from_pgn(
                _pgn_with(Date="????.??.??", UTCDate=""),
            )

        self.assertIn("дат", ctx.exception.message.lower())

    def test_unknown_result_raises(self):
        with self.assertRaises(chess.lichess_import.LichessImportError):
            chess.lichess_import.build_game_fields_from_pgn(
                _pgn_with(Result="*"),
            )

    def test_infer_time_control_from_event_name(self):
        for key in ("bullet", "blitz", "rapid", "classical"):
            fields = chess.lichess_import.build_game_fields_from_pgn(
                _pgn_with(Event=f"Rated {key} game", TimeControl=""),
            )
            self.assertEqual(fields["time_control"], key)

    def test_infer_time_control_from_seconds(self):
        cases = [
            ("60+0", "bullet"),
            ("180+0", "blitz"),
            ("600+0", "rapid"),
            ("1800+0", "classical"),
            ("-", "blitz"),
            ("nonsense", "blitz"),
        ]
        for time_control, expected in cases:
            with self.subTest(time_control=time_control):
                fields = chess.lichess_import.build_game_fields_from_pgn(
                    _pgn_with(Event="Casual game", TimeControl=time_control),
                )
                self.assertEqual(fields["time_control"], expected)

    def test_black_win_as_black(self):
        fields = chess.lichess_import.build_game_fields_from_pgn(
            _pgn_with(
                White="other",
                Black="serge2k7",
                Result="0-1",
                BlackRatingDiff="+8",
                WhiteRatingDiff="-8",
            ),
        )
        self.assertEqual(fields["result"], "win")
        self.assertEqual(fields["rating_delta"], 8)
        self.assertEqual(fields["my_color"], "black")

    def test_parse_paste_url_with_color_and_ply(self):
        parsed = chess.lichess_import.parse_lichess_paste_url(
            "https://lichess.org/AbCdEfGh/black#42",
        )
        self.assertEqual(parsed["lichess_id"], "AbCdEfGh")
        self.assertEqual(parsed["color"], "black")
        self.assertEqual(parsed["ply"], 42)
        self.assertEqual(
            chess.lichess_import.build_lichess_game_url(
                "AbCdEfGh",
                color="black",
                ply=42,
            ),
            "https://lichess.org/AbCdEfGh/black#42",
        )

    def test_parse_paste_url_empty(self):
        parsed = chess.lichess_import.parse_lichess_paste_url("")
        self.assertEqual(parsed["lichess_id"], "")

    def test_build_lichess_game_url_defaults_color(self):
        self.assertEqual(
            chess.lichess_import.build_lichess_game_url("AbCdEfGh", color=""),
            "https://lichess.org/AbCdEfGh/white",
        )

    def test_title_needs_ascii_slug_fallback(self):
        self.assertTrue(
            chess.lichess_import.title_needs_ascii_slug_fallback("тест"),
        )
        self.assertFalse(
            chess.lichess_import.title_needs_ascii_slug_fallback("Nice game"),
        )
        self.assertFalse(
            chess.lichess_import.title_needs_ascii_slug_fallback(""),
        )


class LichessFetchPgnTests(TestCase):
    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_success(self, urlopen_mock):
        urlopen_mock.return_value = _mock_urlopen_bytes(
            SAMPLE_PGN.encode("utf-8"),
        )
        text = chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")
        self.assertIn("[White", text)

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_http_404(self, urlopen_mock):
        urlopen_mock.side_effect = urllib.error.HTTPError(
            "https://lichess.org/game/export/AbCdEfGh",
            404,
            "Not Found",
            hdrs=None,
            fp=None,
        )
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertEqual(ctx.exception.status_code, 404)
        self.assertIn("не найдена", ctx.exception.message.lower())

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_http_502(self, urlopen_mock):
        urlopen_mock.side_effect = urllib.error.HTTPError(
            "https://lichess.org/game/export/AbCdEfGh",
            502,
            "Bad Gateway",
            hdrs=None,
            fp=None,
        )
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertEqual(ctx.exception.status_code, 502)

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_timeout(self, urlopen_mock):
        urlopen_mock.side_effect = TimeoutError("timed out")
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertEqual(ctx.exception.status_code, 502)
        self.assertIn("скачать", ctx.exception.message.lower())

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_url_error(self, urlopen_mock):
        urlopen_mock.side_effect = urllib.error.URLError("dns fail")
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertEqual(ctx.exception.status_code, 502)

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_oversize(self, urlopen_mock):
        response = mock.MagicMock()
        big_chunk = b"x" * (64 * 1024)
        # Keep returning data until oversize check fires.
        response.read.side_effect = [big_chunk] * 10
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        with mock.patch.object(
            chess.lichess_import,
            "LICHESS_PGN_MAX_BYTES",
            100_000,
        ):
            with self.assertRaises(
                chess.lichess_import.LichessImportError,
            ) as ctx:
                chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertEqual(ctx.exception.status_code, 502)
        self.assertIn("большой", ctx.exception.message.lower())

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_bad_encoding(self, urlopen_mock):
        urlopen_mock.return_value = _mock_urlopen_bytes(b"\xff\xfe[White")
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertIn("кодировк", ctx.exception.message.lower())

    @mock.patch("chess.lichess_import.urllib.request.urlopen")
    def test_fetch_non_pgn(self, urlopen_mock):
        urlopen_mock.return_value = _mock_urlopen_bytes(
            b"<!DOCTYPE html>not pgn",
        )
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.fetch_lichess_pgn("AbCdEfGh")

        self.assertIn("не похож", ctx.exception.message.lower())


class LichessImportGameTests(TestCase):
    def test_unique_slug_collision(self):
        chess.models.SpecialGame.objects.create(
            title="Same",
            slug="same-title",
            opponent="a",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        slug = chess.lichess_import.unique_slug_for("Same Title")
        self.assertEqual(slug, "same-title-2")

    def test_unique_slug_exclude_pk(self):
        game = chess.models.SpecialGame.objects.create(
            title="Keep",
            slug="keep-slug",
            opponent="a",
            result="win",
            platform="lichess",
            time_control="blitz",
        )
        slug = chess.lichess_import.unique_slug_for(
            "Keep Slug",
            exclude_pk=game.pk,
        )
        self.assertEqual(slug, "keep-slug")

    def test_import_empty_url(self):
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.import_lichess_game(game_url="")

        self.assertIn("ссылк", ctx.exception.message.lower())

    def test_import_bad_url(self):
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.import_lichess_game(
                game_url="https://example.com/not-lichess",
            )

        self.assertIn("id", ctx.exception.message.lower())

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_duplicate_lichess_id_raises(self, _thumb, _pgn):
        chess.models.SpecialGame.objects.create(
            title="Existing",
            slug="existing",
            lichess_id="AbCdEfGh",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.import_lichess_game(
                game_url="https://lichess.org/AbCdEfGh",
                title="Dup",
            )

        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("уже есть", ctx.exception.message)

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_duplicate_draft_also_raises(self, _thumb, _pgn):
        chess.models.SpecialGame.objects.create(
            title="Draft leftover",
            slug="lichess-abcdefgh",
            lichess_id="AbCdEfGh",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=False,
        )
        with self.assertRaises(chess.lichess_import.LichessImportError) as ctx:
            chess.lichess_import.import_lichess_game(
                game_url="https://lichess.org/AbCdEfGh",
                title="Draft done",
            )

        self.assertEqual(ctx.exception.status_code, 409)

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_slug_collision_gets_suffix(self, _thumb, _pgn):
        chess.models.SpecialGame.objects.create(
            title="Krasivyj mat",
            slug="krasivyj-mat",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        game = chess.lichess_import.import_lichess_game(
            game_url="https://lichess.org/AbCdEfGh",
            title="Krasivyj mat",
        )
        self.assertEqual(game.slug, "krasivyj-mat-2")

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_save_validation_error_message_dict(self, _thumb, _pgn):
        from django.core.exceptions import ValidationError

        with mock.patch.object(
            chess.models.SpecialGame,
            "save",
            side_effect=ValidationError({"title": ["too long", "required"]}),
        ):
            with self.assertRaises(
                chess.lichess_import.LichessImportError,
            ) as ctx:
                chess.lichess_import.import_lichess_game(
                    game_url="https://lichess.org/AbCdEfGh",
                    title="Valid title",
                )

        message = ctx.exception.message.lower()
        self.assertIn("too long", message)
        self.assertIn("required", message)

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_save_validation_error_plain_message(self, _thumb, _pgn):
        from django.core.exceptions import ValidationError

        with mock.patch.object(
            chess.models.SpecialGame,
            "save",
            side_effect=ValidationError("plain failure"),
        ):
            with self.assertRaises(
                chess.lichess_import.LichessImportError,
            ) as ctx:
                chess.lichess_import.import_lichess_game(
                    game_url="https://lichess.org/AbCdEfGh",
                    title="Valid title",
                )

        self.assertIn("plain failure", ctx.exception.message.lower())

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        side_effect=RuntimeError("thumb down"),
    )
    def test_import_continues_when_thumb_fetch_fails(self, _thumb, _pgn):
        game = chess.lichess_import.import_lichess_game(
            game_url="https://lichess.org/AbCdEfGh",
            title="Thumb fail ok",
        )
        self.assertEqual(game.lichess_id, "AbCdEfGh")
        self.assertTrue(game.ready_to_publish)


@override_settings(AUTHENTICATION_BACKENDS=_TEST_AUTH_BACKENDS)
class StaffLichessImportApiTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.staff_user = User.objects.create_user(
            username="import_staff",
            password="pass12345",
            is_staff=True,
        )

    def setUp(self):
        from django.core.cache import cache

        self.url = reverse("api:staff-chess-game-import")
        # Isolate AI quota counters between cases (each case starts at 1/10).
        cache.clear()
        self._telegram_patcher = mock.patch(
            "core.telegram_notify.schedule_telegram_message",
        )
        self._telegram_patcher.start()
        self.addCleanup(self._telegram_patcher.stop)

    def test_guest_forbidden(self):
        response = self.client.post(
            self.url,
            data={"game_url": "https://lichess.org/AbCdEfGh"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_with_title_publishes(self, _thumb, _pgn):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.post(
            self.url,
            data={
                "game_url": "https://lichess.org/AbCdEfGh/white",
                "title": "Krasivyj mat",
                "description": "Тест",
                "is_featured": True,
                "show_on_home": False,
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        payload = response.json()
        self.assertTrue(payload["ready_to_publish"])
        self.assertIn("добавлена", payload["message"].lower())
        self.assertNotIn("архив", payload["message"].lower())
        game = chess.models.SpecialGame.objects.get(lichess_id="AbCdEfGh")
        self.assertEqual(game.title, "Krasivyj mat")
        self.assertEqual(game.slug, "krasivyj-mat")
        self.assertTrue(game.ready_to_publish)
        self.assertTrue(game.is_featured)
        self.assertEqual(game.rating_delta, 6)
        self.assertEqual(game.game_url, "https://lichess.org/AbCdEfGh/white")

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_without_title_uses_opening(
        self,
        _thumb,
        _pgn,
    ):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.post(
            self.url,
            data={"game_url": "https://lichess.org/AbCdEfGh"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        payload = response.json()
        self.assertTrue(payload["ready_to_publish"])
        self.assertIn("добавлена", payload["message"].lower())
        game = chess.models.SpecialGame.objects.get(lichess_id="AbCdEfGh")
        self.assertEqual(
            game.title,
            "French Defense vs andari_061221 (победа)",
        )
        self.assertTrue(game.ready_to_publish)
        self.assertEqual(
            game.description_status,
            chess.models.SpecialGame.DescriptionStatus.PENDING,
        )

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_cyrillic_title_uses_ascii_fallback_slug(self, _thumb, _pgn):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.post(
            self.url,
            data={
                "game_url": "https://lichess.org/AbCdEfGh",
                "title": "тест",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        game = chess.models.SpecialGame.objects.get(lichess_id="AbCdEfGh")
        self.assertEqual(game.title, "тест")
        self.assertTrue(game.ready_to_publish)
        self.assertRegex(game.slug, r"^lichess-abcdefgh")

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_keeps_ply_from_pasted_url(self, _thumb, _pgn):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.post(
            self.url,
            data={
                "game_url": "https://lichess.org/AbCdEfGh/black#42",
                "title": "With ply",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201, response.content)
        game = chess.models.SpecialGame.objects.get(lichess_id="AbCdEfGh")
        # Color comes from PGN (white for SAMPLE_PGN); ply kept from paste.
        self.assertEqual(
            game.game_url,
            "https://lichess.org/AbCdEfGh/white#42",
        )

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_rejects_existing_lichess_id_even_as_draft(self, _thumb, _pgn):
        chess.models.SpecialGame.objects.create(
            title="Draft leftover",
            slug="lichess-abcdefgh",
            lichess_id="AbCdEfGh",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=False,
        )
        core.test_utils.otp_login_client(self.client, self.staff_user)
        response = self.client.post(
            self.url,
            data={
                "game_url": "https://lichess.org/AbCdEfGh",
                "title": "Draft done",
            },
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409, response.content)
        self.assertIn("уже есть", response.json()["detail"])
        self.assertEqual(
            chess.models.SpecialGame.objects.filter(
                lichess_id="AbCdEfGh",
            ).count(),
            1,
        )

    def test_lichess_import_error_returns_json(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        with mock.patch(
            "chess.lichess_import.import_lichess_game",
            side_effect=chess.lichess_import.LichessImportError(
                "Партия на Lichess не найдена.",
                status_code=404,
            ),
        ):
            response = self.client.post(
                self.url,
                data={"game_url": "https://lichess.org/AbCdEfGh"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json()["detail"],
            "Партия на Lichess не найдена.",
        )

    def test_lichess_import_error_502_json(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        with mock.patch(
            "chess.lichess_import.import_lichess_game",
            side_effect=chess.lichess_import.LichessImportError(
                "Не удалось скачать PGN с Lichess.",
                status_code=502,
            ),
        ):
            response = self.client.post(
                self.url,
                data={"game_url": "https://lichess.org/AbCdEfGh"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 502)
        self.assertIn("detail", response.json())

    def test_lichess_import_error_409_json(self):
        core.test_utils.otp_login_client(self.client, self.staff_user)
        with mock.patch(
            "chess.lichess_import.import_lichess_game",
            side_effect=chess.lichess_import.LichessImportError(
                "already exists",
                status_code=409,
            ),
        ):
            response = self.client.post(
                self.url,
                data={"game_url": "https://lichess.org/AbCdEfGh"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 409)

    @mock.patch("core.telegram_notify.schedule_telegram_message")
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    def test_ai_generate_quota_returns_429(
        self,
        _pgn,
        _thumb,
        send_mock,
    ):
        from django.core.cache import cache

        cache.clear()
        core.test_utils.otp_login_client(self.client, self.staff_user)
        with mock.patch.object(
            chess.description_quota,
            "AI_HOUR_LIMIT",
            1,
        ):
            first = self.client.post(
                self.url,
                data={
                    "game_url": "https://lichess.org/QuotaHr01",
                    "title": "AI one",
                    "generate_description": True,
                },
                content_type="application/json",
            )
            self.assertEqual(first.status_code, 201, first.content)
            send_mock.assert_called()
            second = self.client.post(
                self.url,
                data={
                    "game_url": "https://lichess.org/QuotaHr02",
                    "title": "AI two",
                    "generate_description": True,
                },
                content_type="application/json",
            )

        self.assertEqual(second.status_code, 429, second.content)
        self.assertIn("час", second.json()["detail"])

    def test_import_rejects_missing_csrf_when_enforced(self):
        from django.test import Client

        csrf_client = Client(enforce_csrf_checks=True)
        core.test_utils.otp_login_client(csrf_client, self.staff_user)
        response = csrf_client.post(
            self.url,
            data={"game_url": "https://lichess.org/AbCdEfGh"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    @mock.patch(
        "chess.lichess_import.fetch_lichess_pgn",
        return_value=SAMPLE_PGN,
    )
    @mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_import_accepts_csrf_header(self, _thumb, _pgn):
        from django.test import Client

        csrf_client = Client(enforce_csrf_checks=True)
        core.test_utils.otp_login_client(csrf_client, self.staff_user)
        csrf_client.get(reverse("api:auth-me"))
        token = csrf_client.cookies["csrftoken"].value
        response = csrf_client.post(
            self.url,
            data={
                "game_url": "https://lichess.org/AbCdEfGh",
                "title": "CSRF OK",
            },
            content_type="application/json",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 201, response.content)

    def test_import_throttled_after_limit(self):
        from django.core.cache import cache

        from api.staff_chess import StaffImportRateThrottle

        cache.clear()
        core.test_utils.otp_login_client(self.client, self.staff_user)
        game = chess.models.SpecialGame.objects.create(
            title="Throttle",
            slug="throttle-game",
            lichess_id="ThRoTtLe1",
            opponent="x",
            result="win",
            platform="lichess",
            time_control="blitz",
            ready_to_publish=True,
        )
        with mock.patch.object(
            StaffImportRateThrottle,
            "rate",
            "2/min",
            create=True,
        ):
            with mock.patch(
                "chess.lichess_import.import_lichess_game",
                return_value=game,
            ):
                for _ in range(2):
                    ok = self.client.post(
                        self.url,
                        data={"game_url": "https://lichess.org/AbCdEfGh"},
                        content_type="application/json",
                    )
                    self.assertEqual(ok.status_code, 201, ok.content)

                limited = self.client.post(
                    self.url,
                    data={"game_url": "https://lichess.org/AbCdEfGh"},
                    content_type="application/json",
                )

        self.assertEqual(limited.status_code, 429)

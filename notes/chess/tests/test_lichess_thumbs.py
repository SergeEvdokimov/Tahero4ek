__all__ = ["LichessBoardThumbTests"]

from io import StringIO
import unittest.mock
from urllib import error as urllib_error

from django.core.files.base import ContentFile
from django.core.management import call_command
from django.test import TestCase

import chess.lichess_thumbs
import chess.models


class LichessBoardThumbTests(TestCase):
    def setUp(self):
        self.game = chess.models.SpecialGame.objects.create(
            title="Thumb test",
            slug="thumb-test",
            opponent="Bot",
            result="win",
            platform="lichess",
            time_control="blitz",
            game_url="https://lichess.org/abcdefgh",
            pgn="",
            description="",
            ready_to_publish=True,
        )

    def test_skips_non_lichess(self):
        self.game.platform = "chesscom"
        self.game.save(update_fields=["platform"])
        self.assertFalse(
            chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
        )

    def test_skips_when_no_lichess_id(self):
        self.game.game_url = "https://example.com/not-lichess"
        self.game.save(update_fields=["game_url"])
        self.assertFalse(
            chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
        )

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_saves_gif_payload(self, urlopen_mock):
        payload = b"GIF89a" + (b"\x00" * 32)
        response = unittest.mock.MagicMock()
        response.headers = {"Content-Type": "image/gif"}
        response.read.side_effect = [payload, b""]
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        ok = chess.lichess_thumbs.fetch_lichess_board_thumb(self.game)
        self.game.refresh_from_db()

        self.assertTrue(ok)
        self.assertTrue(bool(self.game.board_thumb))
        self.assertTrue(self.game.board_thumb.name.endswith(".gif"))

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_skips_existing_unless_forced(self, urlopen_mock):
        self.game.board_thumb.save(
            "existing.gif",
            ContentFile(b"GIF89a" + b"\x00" * 8),
            save=True,
        )
        ok = chess.lichess_thumbs.fetch_lichess_board_thumb(self.game)
        self.assertTrue(ok)
        urlopen_mock.assert_not_called()

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_force_redownloads(self, urlopen_mock):
        self.game.board_thumb.save(
            "existing.gif",
            ContentFile(b"GIF89a" + b"\x00" * 8),
            save=True,
        )
        payload = b"GIF89a" + (b"\x01" * 32)
        response = unittest.mock.MagicMock()
        response.headers = {"Content-Type": "image/gif"}
        response.read.side_effect = [payload, b""]
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        ok = chess.lichess_thumbs.fetch_lichess_board_thumb(
            self.game,
            force=True,
        )
        self.assertTrue(ok)
        urlopen_mock.assert_called_once()

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_network_error_returns_false(self, urlopen_mock):
        urlopen_mock.side_effect = urllib_error.URLError("boom")
        self.assertFalse(
            chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
        )

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_unexpected_content_type_returns_false(self, urlopen_mock):
        response = unittest.mock.MagicMock()
        response.headers = {"Content-Type": "text/html"}
        response.read.side_effect = [b"<html>", b""]
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response
        self.assertFalse(
            chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
        )

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_non_gif_payload_returns_false(self, urlopen_mock):
        response = unittest.mock.MagicMock()
        response.headers = {"Content-Type": "image/png"}
        response.read.side_effect = [b"\x89PNG", b""]
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response
        self.assertFalse(
            chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
        )

    @unittest.mock.patch("chess.lichess_thumbs.urllib.request.urlopen")
    def test_oversize_thumb_returns_false(self, urlopen_mock):
        response = unittest.mock.MagicMock()
        response.headers = {"Content-Type": "image/gif"}
        chunk = b"GIF89a" + (b"\x00" * (64 * 1024))
        response.read.side_effect = [chunk] * 40
        response.__enter__.return_value = response
        response.__exit__.return_value = False
        urlopen_mock.return_value = response

        with unittest.mock.patch.object(
            chess.lichess_thumbs,
            "LICHESS_THUMB_MAX_BYTES",
            100_000,
        ):
            self.assertFalse(
                chess.lichess_thumbs.fetch_lichess_board_thumb(self.game),
            )

    @unittest.mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=True,
    )
    def test_sync_counts_ok_and_skipped(self, fetch_mock):
        self.game.board_thumb.save(
            "existing.gif",
            ContentFile(b"GIF89a" + b"\x00" * 8),
            save=True,
        )
        other = chess.models.SpecialGame.objects.create(
            title="Thumb two",
            slug="thumb-two",
            opponent="Bot2",
            result="win",
            platform="lichess",
            time_control="blitz",
            game_url="https://lichess.org/hgfedcba",
            ready_to_publish=True,
        )
        result = chess.lichess_thumbs.sync_lichess_board_thumbs(force=False)
        self.assertEqual(result["skipped"], 1)
        self.assertEqual(result["ok"], 1)
        self.assertEqual(result["failed"], 0)
        fetch_mock.assert_called_once()
        self.assertEqual(fetch_mock.call_args.args[0].pk, other.pk)

    @unittest.mock.patch(
        "chess.lichess_thumbs.fetch_lichess_board_thumb",
        return_value=False,
    )
    def test_sync_counts_failed(self, _fetch_mock):
        result = chess.lichess_thumbs.sync_lichess_board_thumbs(force=False)
        self.assertEqual(result["failed"], 1)
        self.assertEqual(result["ok"], 0)

    @unittest.mock.patch(
        "chess.lichess_thumbs.sync_lichess_board_thumbs",
        return_value={"ok": 1, "failed": 0, "skipped": 2},
    )
    def test_management_command_output(self, sync_mock):
        out = StringIO()
        call_command("sync_lichess_board_thumbs", stdout=out)
        sync_mock.assert_called_once_with(force=False)
        self.assertIn("ok=1", out.getvalue())
        self.assertIn("skipped=2", out.getvalue())

    @unittest.mock.patch(
        "chess.lichess_thumbs.sync_lichess_board_thumbs",
        return_value={"ok": 0, "failed": 0, "skipped": 0},
    )
    def test_management_command_force(self, sync_mock):
        call_command("sync_lichess_board_thumbs", force=True)
        sync_mock.assert_called_once_with(force=True)

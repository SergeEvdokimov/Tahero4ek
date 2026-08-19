__all__ = ["ApiChessUnitHelpersTests", "ApiExperienceSerializeDocumentTests"]

from unittest import mock

import django.test
from django.test import RequestFactory

import api.chess as api_chess
import api.experience as api_experience
import api.utils


class ApiChessUnitHelpersTests(django.test.SimpleTestCase):
    def test_parse_page_number(self):
        self.assertEqual(api_chess._parse_page_number("3"), 3)
        self.assertEqual(api_chess._parse_page_number(None), 1)
        self.assertEqual(api_chess._parse_page_number("nope"), 1)

    def test_build_lichess_payload_edges(self):
        game = mock.Mock()
        game.platform = "chesscom"
        game.game_url = "https://chess.com/game/1"
        self.assertIsNone(api_chess.build_lichess_payload(game))

        game.platform = "lichess"
        game.game_url = "javascript:alert(1)"
        self.assertIsNone(api_chess.build_lichess_payload(game))

        game.game_url = "https://lichess.org/not-valid"
        with mock.patch(
            "api.chess.chess_filters.get_lichess_id",
            return_value="",
        ):
            self.assertIsNone(api_chess.build_lichess_payload(game))

        game.game_url = "https://lichess.org/abcdefgh/white"
        with (
            mock.patch(
                "api.chess.chess_filters.get_lichess_id",
                return_value="abcdefgh",
            ),
            mock.patch(
                "api.chess.chess_filters.get_lichess_color",
                return_value="white",
            ),
        ):

            payload = api_chess.build_lichess_payload(game)

        self.assertEqual(payload["id"], "abcdefgh")
        self.assertIn("/white?", payload["embed_url"])

        with (
            mock.patch(
                "api.chess.chess_filters.get_lichess_id",
                return_value="abcdefgh",
            ),
            mock.patch(
                "api.chess.chess_filters.get_lichess_color",
                return_value="",
            ),
        ):

            payload = api_chess.build_lichess_payload(game)

        self.assertTrue(payload["embed_url"].endswith("?theme=auto&bg=light"))


class ApiExperienceSerializeDocumentTests(django.test.SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.request = self.factory.get("/")

    def test_serialize_document_handles_missing_file(self):
        document = mock.Mock()
        document.id = 9
        document.title = "Missing"
        document.uploaded_at = "2024-01-01"

        class MissingFile:
            name = "experience_documents/gone.pdf"

            @property
            def size(self):
                raise FileNotFoundError("gone")

        document.document_file = MissingFile()

        payload = api_experience.serialize_document(self.request, document)
        self.assertIsNone(payload["size"])
        self.assertEqual(payload["filename"], "gone.pdf")
        self.assertEqual(
            payload["download_url"],
            api.utils.experience_document_download_url(self.request, 9),
        )

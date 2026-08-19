__all__ = ["ApiUtilsTests"]

from unittest import mock

from django.test import RequestFactory, SimpleTestCase

import api.utils


class ApiUtilsTests(SimpleTestCase):
    def setUp(self):
        self.factory = RequestFactory()
        self.request = self.factory.get("/")

    def test_absolute_uri_empty(self):
        self.assertIsNone(api.utils.absolute_uri(self.request, ""))
        self.assertIsNone(api.utils.absolute_uri(self.request, None))

    def test_absolute_uri_already_absolute(self):
        self.assertEqual(
            api.utils.absolute_uri(self.request, "https://cdn.example/a.png"),
            "https://cdn.example/a.png",
        )
        self.assertEqual(
            api.utils.absolute_uri(self.request, "http://cdn.example/a.png"),
            "http://cdn.example/a.png",
        )

    def test_absolute_uri_relative(self):
        uri = api.utils.absolute_uri(self.request, "/media/x.png")
        self.assertEqual(uri, "/media/x.png")
        self.assertEqual(
            api.utils.absolute_uri(self.request, "media/x.png"),
            "/media/x.png",
        )

    def test_absolute_uri_rewrites_internal_host(self):
        self.assertEqual(
            api.utils.absolute_uri(
                self.request,
                "http://web:8000/media/x.png",
            ),
            "/media/x.png",
        )

    def test_absolute_uri_keeps_public_absolute(self):
        self.assertEqual(
            api.utils.absolute_uri(
                self.request,
                "https://tahero4ek.ru/media/x.png",
            ),
            "https://tahero4ek.ru/media/x.png",
        )

    def test_absolute_media_missing_field(self):
        self.assertIsNone(api.utils.absolute_media(self.request, None))
        fake = mock.Mock()
        fake.name = ""
        self.assertIsNone(api.utils.absolute_media(self.request, fake))

    def test_absolute_media_storage_missing(self):
        fake = mock.Mock()
        fake.name = "chess/missing.gif"
        fake.storage.exists.return_value = False
        self.assertIsNone(api.utils.absolute_media(self.request, fake))

    def test_absolute_media_ok(self):
        fake = mock.Mock()
        fake.name = "chess/ok.gif"
        fake.url = "/media/chess/ok.gif"
        fake.storage.exists.return_value = True
        uri = api.utils.absolute_media(self.request, fake)
        self.assertTrue(uri.endswith("/media/chess/ok.gif"))

    def test_absolute_media_oserror(self):
        class BrokenField:
            name = "chess/broken.gif"
            storage = mock.Mock()

            @property
            def url(self):
                raise OSError("boom")

        BrokenField.storage.exists.return_value = True
        self.assertIsNone(
            api.utils.absolute_media(self.request, BrokenField()),
        )

    def test_safe_http_url_none_and_empty(self):
        self.assertIsNone(api.utils.safe_http_url(None))
        self.assertIsNone(api.utils.safe_http_url(""))
        self.assertIsNone(api.utils.safe_http_url("   "))

    def test_safe_http_url_rejects_javascript(self):
        self.assertIsNone(api.utils.safe_http_url("javascript:alert(1)"))
        self.assertIsNone(api.utils.safe_http_url("data:text/html,hi"))
        self.assertIsNone(api.utils.safe_http_url("ftp://example.com/a"))

    def test_safe_http_url_rejects_missing_netloc(self):
        self.assertIsNone(api.utils.safe_http_url("https://"))
        self.assertIsNone(api.utils.safe_http_url("/relative/path"))

    def test_safe_http_url_accepts_http_https(self):
        self.assertEqual(
            api.utils.safe_http_url("https://lichess.org/abc12345"),
            "https://lichess.org/abc12345",
        )
        self.assertEqual(
            api.utils.safe_http_url(" http://example.com/x "),
            "http://example.com/x",
        )

    def test_experience_document_download_url(self):
        url = api.utils.experience_document_download_url(self.request, 7)
        self.assertTrue(
            url.startswith("/download/experience-document/7/?t="),
        )
        view_url = api.utils.experience_document_download_url(
            self.request,
            7,
            inline=True,
        )
        self.assertTrue(
            view_url.startswith("/download/experience-document/7/view/?t="),
        )

    def test_game_thumb_url_prefers_main_image(self):
        game = mock.Mock()
        main = mock.Mock()
        main.name = "main.png"
        main.url = "/media/main.png"
        main.storage.exists.return_value = True
        game.main_image = main
        game.board_thumb = None
        uri = api.utils.game_thumb_url(self.request, game)
        self.assertTrue(uri.endswith("/media/main.png"))

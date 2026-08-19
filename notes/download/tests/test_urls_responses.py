__all__ = ["DownloadURLTests", "DownloadResponseTests"]

import pathlib

import django.core.files.uploadedfile
import django.test
import django.urls

import core.test_utils
import download.tests.helpers as download_test_helpers
import experience.models


class DownloadURLTests(django.test.TestCase):
    """Тесты URL маршрутов download приложения"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()

    def test_url_resolution_experience_document(self):
        """Тест разрешения URL для скачивания документов опыта"""
        url = django.urls.reverse(
            "download:download_experience_document",
            args=[1],
        )
        self.assertEqual(url, "/download/experience-document/1/")

    def test_url_access_nonexistent_document_requires_token(self):
        """Без токена — 403; с токеном для несуществующего id — 404."""
        response = self.client.get("/download/experience-document/999/")
        self.assertEqual(response.status_code, 403)
        response = self.client.get(
            download_test_helpers.download_url(999),
        )
        self.assertEqual(response.status_code, 404)


class DownloadResponseTests(django.test.TestCase):
    """Тесты ответов при скачивании"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.experience = experience.models.Experience.objects.create(
            title="Response Test",
            company="Test Corp",
            start_date="2020-01-01",
        )
        cls.created_files = []

    def test_download_response_headers(self):
        """Тест правильности заголовков ответа"""
        test_file = django.core.files.uploadedfile.SimpleUploadedFile(
            "test_headers.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )

        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Headers Test Document",
            document_file=test_file,
        )
        self.created_files.append(document.document_file.path)

        response = self.client.get(
            download_test_helpers.download_url(document.id),
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn(".pdf", response["Content-Disposition"])
        self.assertIsNotNone(response.get("Content-Type"))
        self.assertIsNotNone(response.get("Content-Length"))

    @classmethod
    def tearDown(cls):
        for file_path in cls.created_files:
            path_obj = pathlib.Path(file_path)
            if path_obj.exists():
                try:
                    path_obj.unlink()
                except (PermissionError, OSError):
                    pass

        cls.experience.delete()

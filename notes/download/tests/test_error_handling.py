__all__ = [
    "DownloadErrorHandlingTests",
    "DownloadUnexpectedErrorTests",
]

import unittest.mock

import django.test
import django.urls
import parameterized

import download.tests.helpers as download_test_helpers
import experience.models


class DownloadErrorHandlingTests(django.test.TestCase):
    """Тесты обработки ошибок при скачивании"""

    @classmethod
    def setUpTestData(cls):
        cls.experience = experience.models.Experience.objects.create(
            title="Test Experience",
            company="Test Company",
            start_date="2020-01-01",
        )

    def setUp(self):
        self.client = django.test.Client()

    @parameterized.parameterized.expand([999, 0, 9999])
    def test_download_nonexistent_document(self, invalid_id):
        """Несуществующий id → 404 с русским текстом (не Django HTML)."""
        response = self.client.get(
            download_test_helpers.download_url(invalid_id),
        )

        self.assertEqual(response.status_code, 404)
        body = response.content.decode()
        self.assertIn("Ошибка при загрузке документа", body)
        self.assertNotIn("<!DOCTYPE html>", body.lower())

    def test_download_document_with_missing_file(self):
        """Тест скачивания документа, когда файл отсутствует на диске"""
        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Missing File Document",
            document_file="nonexistent/path/file.pdf",
        )

        response = self.client.get(
            download_test_helpers.download_url(document.id),
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn("Файл документа не найден", response.content.decode())


class DownloadUnexpectedErrorTests(django.test.TestCase):
    def setUp(self):
        self.client = django.test.Client()
        self.experience = experience.models.Experience.objects.create(
            title="Unexpected",
            company="Corp",
            start_date="2020-01-01",
        )

    def test_unexpected_exception_returns_russian_404(self):
        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Boom",
            document_file="experience_documents/boom.pdf",
        )
        url = download_test_helpers.download_url(document.id)
        with unittest.mock.patch(
            "download.views.pathlib.Path.exists",
            side_effect=RuntimeError("disk failure"),
        ):
            response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertIn(
            "Ошибка при загрузке документа",
            response.content.decode(),
        )

    def test_does_not_exist_branch_via_mock(self):
        """Legacy DoesNotExist handler (unreachable via get_object_or_404)."""
        url = download_test_helpers.download_url(1)
        with unittest.mock.patch(
            "django.shortcuts.get_object_or_404",
            side_effect=experience.models.ExperienceDocument.DoesNotExist,
        ):
            response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertIn("Документ не найден", response.content.decode())

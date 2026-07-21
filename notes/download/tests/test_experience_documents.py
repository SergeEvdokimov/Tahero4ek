__all__ = ["DownloadExperienceDocumentTests"]

import pathlib

import django.core.files.uploadedfile
import django.test
import django.urls

import core.test_utils
import experience.models


class DownloadExperienceDocumentTests(django.test.TestCase):
    """Тесты для скачивания документов опыта"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.experience = experience.models.Experience.objects.create(
            title="Test Experience",
            company="Test Company",
            start_date="2020-01-01",
            experience_type="work",
            is_active=True,
        )
        cls.created_files = []

    def test_download_experience_document_success_pdf(self):
        """Тест успешного скачивания PDF документа"""
        test_file = django.core.files.uploadedfile.SimpleUploadedFile(
            "test.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )

        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Test PDF Document",
            document_file=test_file,
        )
        self.created_files.append(document.document_file.path)

        url = django.urls.reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn(".pdf", response["Content-Disposition"])

    def test_download_experience_document_success_image(self):
        """Тест успешного скачивания изображения"""
        test_file = django.core.files.uploadedfile.SimpleUploadedFile(
            "test.png",
            core.test_utils.MINIMAL_PNG_BYTES,
            content_type="image/png",
        )

        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Test PNG Document",
            document_file=test_file,
        )
        self.created_files.append(document.document_file.path)

        url = django.urls.reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn(".png", response["Content-Disposition"])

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

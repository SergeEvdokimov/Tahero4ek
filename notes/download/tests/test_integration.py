__all__ = ["DownloadIntegrationTests"]

import pathlib

import django.core.files.uploadedfile
import django.test
from django.urls import reverse

import core.test_utils
import experience.models


class DownloadIntegrationTests(django.test.TestCase):
    """Интеграционные тесты скачивания"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.experience = experience.models.Experience.objects.create(
            title="Integration Test",
            company="Test Corp",
            start_date="2020-01-01",
        )
        cls.created_files = []

    def test_complete_download_workflow(self):
        """Тест полного workflow скачивания"""
        test_file = django.core.files.uploadedfile.SimpleUploadedFile(
            "integration_test.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )

        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Integration Test Document",
            document_file=test_file,
        )
        self.created_files.append(document.document_file.path)

        url = reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        self.assertIn(".pdf", response["Content-Disposition"])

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

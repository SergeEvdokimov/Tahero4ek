__all__ = ["DownloadErrorHandlingTests"]

import django.test
import django.urls
import parameterized

import experience.models


class DownloadErrorHandlingTests(django.test.TestCase):
    """Тесты обработки ошибок при скачивании"""

    @classmethod
    def setUp(cls):
        cls.client = django.test.Client()
        cls.experience = experience.models.Experience.objects.create(
            title="Test Experience",
            company="Test Company",
            start_date="2020-01-01",
        )

    @parameterized.parameterized.expand([999, 0, 9999])
    def test_download_nonexistent_document(self, invalid_id):
        """Тест скачивания несуществующего документа"""
        url = django.urls.reverse(
            "download:download_experience_document",
            args=[invalid_id],
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertIn(
            "Ошибка при загрузке документа",
            response.content.decode(),
        )

    def test_download_document_with_missing_file(self):
        """Тест скачивания документа, когда файл отсутствует на диске"""
        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Missing File Document",
            document_file="nonexistent/path/file.pdf",
        )

        url = django.urls.reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertIn("Файл документа не найден", response.content.decode())

    @classmethod
    def tearDown(cls):
        cls.experience.delete()

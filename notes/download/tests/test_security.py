__all__ = ["DownloadSecurityTests"]

import pathlib

import django.conf
import django.core.files.uploadedfile
import django.test
import django.urls
import parameterized

import core.test_utils
import download.tests.helpers as download_test_helpers
import experience.models


class DownloadSecurityTests(django.test.TestCase):
    """Path traversal protections for experience document downloads."""

    @classmethod
    def setUpTestData(cls):
        cls.experience = experience.models.Experience.objects.create(
            title="Security Experience",
            company="Test Corp",
            start_date="2020-01-01",
        )

    def setUp(self):
        self.client = django.test.Client()
        self.created_files = []

    def tearDown(self):
        for file_path in self.created_files:
            path_obj = pathlib.Path(file_path)
            if path_obj.exists():
                try:
                    path_obj.unlink()
                except (PermissionError, OSError):
                    pass

    def _create_document(self, filename="safe.pdf", content=None):
        content = (
            content
            if content is not None
            else core.test_utils.MINIMAL_PDF_BYTES
        )
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            filename,
            content,
            content_type="application/pdf",
        )
        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Security Doc",
            document_file=uploaded,
        )
        self.created_files.append(document.document_file.path)
        return document

    def test_safe_pdf_downloads(self):
        document = self._create_document()
        response = self.client.get(
            download_test_helpers.download_url(document.id),
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("attachment", response["Content-Disposition"])
        private_root = pathlib.Path(
            django.conf.settings.PRIVATE_MEDIA_ROOT,
        ).resolve()
        stored = pathlib.Path(document.document_file.path).resolve()
        self.assertTrue(stored.is_relative_to(private_root))

    def test_missing_token_returns_403(self):
        document = self._create_document()
        url = django.urls.reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url)
        self.assertEqual(response.status_code, 403)

    def test_invalid_token_returns_403(self):
        document = self._create_document()
        url = django.urls.reverse(
            "download:download_experience_document",
            args=[document.id],
        )
        response = self.client.get(url, {"t": "deadbeef"})
        self.assertEqual(response.status_code, 403)

    @parameterized.parameterized.expand(
        [
            ("../secret.txt",),
            ("../../outside.pdf",),
            ("..\\..\\windows-secret.txt",),
            ("experience_documents/../../../etc/passwd",),
        ],
    )
    def test_path_traversal_file_name_returns_404(self, traversal_name):
        document = self._create_document()
        private_root = pathlib.Path(
            django.conf.settings.PRIVATE_MEDIA_ROOT,
        ).resolve()
        secret_path = private_root.parent / "download_security_secret.txt"
        secret_payload = b"TOP_SECRET_SHOULD_NOT_DOWNLOAD"
        secret_path.write_bytes(secret_payload)
        self.addCleanup(secret_path.unlink)

        experience.models.ExperienceDocument.objects.filter(
            pk=document.pk,
        ).update(
            document_file=traversal_name,
        )

        url = download_test_helpers.download_url(document.id)
        response = self.client.get(url)

        self.assertEqual(response.status_code, 404)
        self.assertNotIn(secret_payload, response.content)
        self.assertIn(
            "Файл документа не найден",
            response.content.decode("utf-8", errors="replace"),
        )

    def test_absolute_unix_path_in_file_field_returns_404(self):
        document = self._create_document()
        experience.models.ExperienceDocument.objects.filter(
            pk=document.pk,
        ).update(
            document_file="/etc/passwd",
        )
        url = download_test_helpers.download_url(document.id)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 404)

    def test_missing_file_on_disk_returns_404(self):
        document = experience.models.ExperienceDocument.objects.create(
            experience=self.experience,
            title="Ghost",
            document_file="experience_documents/no-such-file.pdf",
        )
        response = self.client.get(
            download_test_helpers.download_url(document.id),
        )
        self.assertEqual(response.status_code, 404)
        self.assertIn("Файл документа не найден", response.content.decode())

    def test_legacy_public_media_root_file_not_served(self):
        """Files under MEDIA_ROOT must not download even with a valid token."""
        document = self._create_document(filename="legacy-only.pdf")
        media_root = pathlib.Path(django.conf.settings.MEDIA_ROOT).resolve()
        legacy_dir = media_root / "experience_documents"
        legacy_dir.mkdir(parents=True, exist_ok=True)
        legacy_path = legacy_dir / "legacy-only.pdf"
        legacy_payload = b"%PDF-1.4 LEGACY_SHOULD_NOT_DOWNLOAD"
        legacy_path.write_bytes(legacy_payload)
        self.created_files.append(str(legacy_path))

        private_path = pathlib.Path(document.document_file.path)
        if private_path.exists():
            private_path.unlink()

        experience.models.ExperienceDocument.objects.filter(
            pk=document.pk,
        ).update(
            document_file="experience_documents/legacy-only.pdf",
        )

        response = self.client.get(
            download_test_helpers.download_url(document.id),
        )
        self.assertEqual(response.status_code, 404)
        self.assertNotIn(legacy_payload, response.content)

    def test_nonexistent_document_id_returns_404(self):
        response = self.client.get(download_test_helpers.download_url(999999))
        self.assertEqual(response.status_code, 404)
        self.assertIn(
            "Ошибка при загрузке документа",
            response.content.decode("utf-8", errors="replace"),
        )

    def test_view_path_also_blocks_traversal(self):
        document = self._create_document()
        experience.models.ExperienceDocument.objects.filter(
            pk=document.pk,
        ).update(
            document_file="../secret.txt",
        )
        response = self.client.get(
            download_test_helpers.download_url(document.id, inline=True),
        )
        self.assertEqual(response.status_code, 404)

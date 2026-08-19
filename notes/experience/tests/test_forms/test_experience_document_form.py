__all__ = ["ExperienceDocumentFormTests"]

import django.core.files.uploadedfile
import django.test

import core.test_utils
import experience.forms


class ExperienceDocumentFormTests(django.test.SimpleTestCase):
    def test_accepts_valid_pdf(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "ok.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "Resume"},
            files={"document_file": uploaded},
        )
        self.assertTrue(form.is_valid(), form.errors)

    def test_rejects_unsupported_extension(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "bad.exe",
            b"MZ executable",
            content_type="application/octet-stream",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "Bad"},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("document_file", form.errors)
        self.assertIn("не поддерживается", str(form.errors["document_file"]))

    def test_rejects_oversized_file(self):
        oversized = b"%PDF-1.4\n" + (b"x" * (10 * 1024 * 1024 + 1))
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "huge.pdf",
            oversized,
            content_type="application/pdf",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "Huge"},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())
        self.assertIn(
            "слишком большой",
            str(form.errors["document_file"]).lower(),
        )

    def test_rejects_mismatched_content(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "fake.pdf",
            core.test_utils.MINIMAL_PNG_BYTES,
            content_type="application/pdf",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "Fake"},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("document_file", form.errors)

    def test_rejects_php_extension(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "shell.php",
            b"<?php echo 1;",
            content_type="application/x-php",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "PHP"},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())

    def test_rejects_js_extension(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "x.js",
            b"alert(1)",
            content_type="application/javascript",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={"title": "JS"},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())

    def test_requires_title(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "ok.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )
        form = experience.forms.ExperienceDocumentForm(
            data={},
            files={"document_file": uploaded},
        )
        self.assertFalse(form.is_valid())
        self.assertIn("title", form.errors)

__all__ = ["FileValidationTests"]

import django.core.files.uploadedfile
import django.test

import core.file_validation
import core.test_utils


class FileValidationTests(django.test.SimpleTestCase):
    def test_accepts_minimal_pdf(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "doc.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )

        core.file_validation.validate_upload_content(uploaded)

    def test_rejects_pdf_extension_with_png_content(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "fake.pdf",
            core.test_utils.MINIMAL_PNG_BYTES,
            content_type="application/pdf",
        )

        with self.assertRaises(django.core.exceptions.ValidationError):
            core.file_validation.validate_upload_content(uploaded)

__all__ = ["FileValidationTests"]

import io
import zipfile

import django.core.exceptions
import django.core.files.uploadedfile
import django.test

import core.file_validation
import core.test_utils


def _minimal_docx_bytes(*, with_document_xml=True):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        if with_document_xml:
            archive.writestr(
                "word/document.xml",
                '<?xml version="1.0"?>'
                '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                'wordprocessingml/2006/main"/>',
            )
        else:

            archive.writestr("readme.txt", "not a word doc")

    return buffer.getvalue()


class FileValidationTests(django.test.SimpleTestCase):
    def test_accepts_minimal_pdf(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "doc.pdf",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="application/pdf",
        )
        core.file_validation.validate_upload_content(uploaded)

    def test_accepts_png(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "pic.png",
            core.test_utils.MINIMAL_PNG_BYTES,
            content_type="image/png",
        )
        core.file_validation.validate_upload_content(uploaded)

    def test_accepts_jpeg_signature(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "pic.jpg",
            b"\xff\xd8\xff" + b"\x00" * 16,
            content_type="image/jpeg",
        )
        core.file_validation.validate_upload_content(uploaded)

    def test_accepts_valid_docx(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "doc.docx",
            _minimal_docx_bytes(),
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "wordprocessingml.document"
            ),
        )
        core.file_validation.validate_upload_content(uploaded)

    def test_rejects_docx_zip_without_document_xml(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "fake.docx",
            _minimal_docx_bytes(with_document_xml=False),
            content_type="application/zip",
        )
        with self.assertRaises(django.core.exceptions.ValidationError) as ctx:

            core.file_validation.validate_upload_content(uploaded)

        self.assertIn("docx", str(ctx.exception).lower())

    def test_rejects_docx_bad_zip(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "broken.docx",
            b"PK\x03\x04" + b"not-a-real-zip-payload",
            content_type="application/zip",
        )
        with self.assertRaises(django.core.exceptions.ValidationError):
            core.file_validation.validate_upload_content(uploaded)

    def test_rejects_unsupported_extension(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "malware.exe",
            b"MZ\x90\x00",
            content_type="application/octet-stream",
        )
        with self.assertRaises(django.core.exceptions.ValidationError) as ctx:

            core.file_validation.validate_upload_content(uploaded)

        self.assertIn("не поддерживается", str(ctx.exception))

    def test_rejects_pdf_extension_with_png_content(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "fake.pdf",
            core.test_utils.MINIMAL_PNG_BYTES,
            content_type="application/pdf",
        )
        with self.assertRaises(django.core.exceptions.ValidationError):
            core.file_validation.validate_upload_content(uploaded)

    def test_rejects_png_extension_with_pdf_content(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "fake.png",
            core.test_utils.MINIMAL_PDF_BYTES,
            content_type="image/png",
        )
        with self.assertRaises(django.core.exceptions.ValidationError):
            core.file_validation.validate_upload_content(uploaded)

    def test_file_extension_helper(self):
        self.assertEqual(core.file_validation.file_extension("a.B.PDF"), "pdf")
        self.assertEqual(core.file_validation.file_extension("noext"), "noext")

    def test_accepts_legacy_doc_ole_signature(self):
        uploaded = django.core.files.uploadedfile.SimpleUploadedFile(
            "old.doc",
            b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\x00" * 8,
            content_type="application/msword",
        )
        core.file_validation.validate_upload_content(uploaded)

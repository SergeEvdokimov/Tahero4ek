__all__ = [
    "FILE_CONTENT_SIGNATURES",
    "validate_upload_content",
    "file_extension",
]

import io
import zipfile

import django.core.exceptions

FILE_CONTENT_SIGNATURES = {
    "pdf": (b"%PDF",),
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
    "doc": (b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1",),
    "docx": (b"PK\x03\x04",),
}


def file_extension(filename):
    return filename.rsplit(".", 1)[-1].lower()


def _read_header(uploaded_file, length=8):
    position = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        return uploaded_file.read(length)
    finally:
        uploaded_file.seek(position)


def _validate_docx_zip(uploaded_file):
    position = uploaded_file.tell()
    try:
        uploaded_file.seek(0)
        payload = uploaded_file.read()
        with zipfile.ZipFile(io.BytesIO(payload)) as archive:
            if "word/document.xml" not in archive.namelist():
                raise django.core.exceptions.ValidationError(
                    "Файл .docx повреждён или не является документом Word.",
                )
    except zipfile.BadZipFile as exc:
        raise django.core.exceptions.ValidationError(
            "Файл .docx повреждён или не является документом Word.",
        ) from exc
    finally:
        uploaded_file.seek(position)


def validate_upload_content(uploaded_file):
    extension = file_extension(uploaded_file.name)
    signatures = FILE_CONTENT_SIGNATURES.get(extension)
    if signatures is None:
        raise django.core.exceptions.ValidationError(
            f"Формат .{extension} не поддерживается.",
        )

    header = _read_header(
        uploaded_file,
        max(len(signature) for signature in signatures),
    )
    if not any(header.startswith(signature) for signature in signatures):
        raise django.core.exceptions.ValidationError(
            "Содержимое файла не соответствует расширению. "
            "Загрузите файл в корректном формате.",
        )

    if extension == "docx":
        _validate_docx_zip(uploaded_file)

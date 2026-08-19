__all__ = ["UploadedFileContentValidator"]

from django.utils.deconstruct import deconstructible

import core.file_validation


@deconstructible
class UploadedFileContentValidator:
    message = (
        "Содержимое файла не соответствует расширению. "
        "Загрузите файл в корректном формате."
    )

    def __call__(self, uploaded_file):
        core.file_validation.validate_upload_content(uploaded_file)

    def __eq__(self, other):
        return isinstance(other, UploadedFileContentValidator)

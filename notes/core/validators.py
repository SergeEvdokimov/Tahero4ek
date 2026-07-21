__all__ = ["UploadedFileContentValidator"]

import core.file_validation


class UploadedFileContentValidator:
    message = (
        "Содержимое файла не соответствует расширению. "
        "Загрузите файл в корректном формате."
    )

    def __call__(self, uploaded_file):
        core.file_validation.validate_upload_content(uploaded_file)

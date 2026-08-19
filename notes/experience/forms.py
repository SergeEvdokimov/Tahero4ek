__all__ = ["ExperienceDocumentForm"]

import django.conf
import django.forms

import core.file_validation
import core.forms
import experience.models


class ExperienceDocumentForm(core.forms.BootstrapForm):
    def clean_document_file(self):
        document_file = self.cleaned_data.get("document_file")
        if document_file:
            # Проверяем расширение файла
            file_extension = document_file.name.split(".")[-1].lower()

            if (
                file_extension
                not in django.conf.settings.ALLOWED_FILE_EXTENSIONS
            ):
                file_extensions = ", ".join(
                    django.conf.settings.ALLOWED_FILE_EXTENSIONS,
                )
                raise django.forms.ValidationError(
                    f"Формат .{file_extension} не поддерживается. "
                    f"Разрешенные форматы: {file_extensions}",
                )

            # Проверяем размер файла (опционально)
            max_size = 10 * 1024 * 1024  # 10MB
            if document_file.size > max_size:
                raise django.forms.ValidationError(
                    "Файл слишком большой. Максимальный размер: "
                    f"{max_size // (1024*1024)}MB",
                )

            core.file_validation.validate_upload_content(document_file)

        return document_file

    class Meta:
        model = experience.models.ExperienceDocument
        fields = [
            experience.models.ExperienceDocument.title.field.name,
            experience.models.ExperienceDocument.document_file.field.name,
        ]
        widgets = {
            "document_file": django.forms.FileInput(
                attrs={"accept": ".pdf,.doc,.docx,.jpg,.jpeg,.png"},
            ),
        }

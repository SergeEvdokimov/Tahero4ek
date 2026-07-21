__all__ = ["ExperienceForm", "ExperienceDocumentForm"]

import django.conf
import django.forms

import core.file_validation
import core.forms
import experience.models


class ExperienceForm(core.forms.BootstrapForm):
    skills = django.forms.ModelMultipleChoiceField(
        queryset=experience.models.Skill.objects.all(),
        required=False,
        label="Навыки",
    )

    class Meta:
        model = experience.models.Experience
        fields = [
            experience.models.Experience.title.field.name,
            experience.models.Experience.company.field.name,
            experience.models.Experience.location.field.name,
            experience.models.Experience.start_date.field.name,
            experience.models.Experience.end_date.field.name,
            experience.models.Experience.currently_working.field.name,
            experience.models.Experience.description.field.name,
            experience.models.Experience.experience_type.field.name,
            experience.models.Experience.order.field.name,
            experience.models.Experience.is_active.field.name,
        ]
        widgets = {
            "start_date": django.forms.DateInput(attrs={"type": "date"}),
            "end_date": django.forms.DateInput(attrs={"type": "date"}),
            "description": django.forms.Textarea(attrs={"rows": 4}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk:
            self.fields["skills"].initial = self.instance.skills.all()

    def clean(self):
        cleaned_data = super().clean()
        currently_working = cleaned_data.get(
            experience.models.Experience.currently_working.field.name,
        )
        end_date = cleaned_data.get(
            experience.models.Experience.end_date.field.name,
        )

        if currently_working and end_date:
            raise django.forms.ValidationError(
                "Нельзя указывать дату окончания при активной работе.",
            )

        return cleaned_data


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

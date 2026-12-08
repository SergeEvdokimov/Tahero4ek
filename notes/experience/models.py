__all__ = ["Experience", "ExperienceDocument", "Skill"]

import django.conf
import django.core.validators
import django.db.models

import core.validators
from experience import storage as experience_storage
import experience.managers


class Experience(django.db.models.Model):
    objects = experience.managers.ExperienceManager()

    EXPERIENCE_TYPES = [
        ("work", "Работа"),
        ("education", "Образование"),
        ("project", "Проект"),
        ("certification", "Сертификация"),
    ]

    CARD_ACCENT_CHOICES = [
        ("ordinary", "Обычный"),
        ("blue", "Синий"),
        ("red", "Красный"),
    ]

    title = django.db.models.CharField(
        max_length=200,
        verbose_name="Должность/Название",
    )
    company = django.db.models.CharField(
        max_length=200,
        verbose_name="Компания/Учреждение",
    )
    location = django.db.models.CharField(
        max_length=200,
        verbose_name="Местоположение",
        blank=True,
    )

    # Гибкая система дат
    start_date = django.db.models.DateField(verbose_name="Дата начала")
    end_date = django.db.models.DateField(
        verbose_name="Дата окончания",
        null=True,
        blank=True,
    )

    currently_working = django.db.models.BooleanField(
        default=False,
        verbose_name="Работаю в настоящее время",
    )

    description = django.db.models.TextField(
        verbose_name="Описание",
        blank=True,
    )

    highlight = django.db.models.CharField(
        max_length=160,
        blank=True,
        verbose_name="Превью для главной",
        help_text="Одна строка для главной",
    )

    experience_type = django.db.models.CharField(
        max_length=20,
        choices=EXPERIENCE_TYPES,
        default="work",
        verbose_name="Тип опыта",
    )

    card_accent = django.db.models.CharField(
        max_length=16,
        choices=CARD_ACCENT_CHOICES,
        default="ordinary",
        verbose_name="Цвет карточки",
    )

    # Мета-данные
    created_at = django.db.models.DateTimeField(auto_now_add=True)
    updated_at = django.db.models.DateTimeField(auto_now=True)
    is_active = django.db.models.BooleanField(
        default=True,
        verbose_name="Активно",
    )

    # Сортировка
    order = django.db.models.IntegerField(
        default=0,
        verbose_name="Порядок отображения",
    )

    class Meta:
        verbose_name = "Опыт"
        verbose_name_plural = "Опыт"
        ordering = ["-start_date", "order"]

    def __str__(self):
        return f"{self.title} - {self.company}"

    def get_absolute_url(self):
        # Public UI is Next.js; Django no longer serves HTML detail pages.
        return f"/experience/{self.pk}"

    @property
    def duration_display(self):
        """Красивое отображение периода"""
        if self.currently_working:
            return f"{self.start_date.strftime('%b %Y')} - настоящее время"

        if self.end_date:
            # Проверяем, совпадают ли месяц и год
            if (
                self.start_date.year == self.end_date.year
                and self.start_date.month == self.end_date.month
            ):
                return f"{self.start_date.strftime('%b %Y')}"

            return (
                f"{self.start_date.strftime('%b %Y')} - "
                f"{self.end_date.strftime('%b %Y')}"
            )

        return f"{self.start_date.strftime('%b %Y')}"


class ExperienceDocument(django.db.models.Model):
    unsupported_file_message = (
        "Формат файла не поддерживается. Разрешенные форматы: "
        f"{', '.join(django.conf.settings.ALLOWED_FILE_EXTENSIONS)}"
    )
    experience = django.db.models.ForeignKey(
        Experience,
        on_delete=django.db.models.CASCADE,
        related_name="documents",
        related_query_name="documents",
        verbose_name="Опыт работы",
    )

    title = django.db.models.CharField(
        max_length=200,
        verbose_name="Название документа",
    )
    document_file = django.db.models.FileField(
        upload_to="experience_documents/%Y/%m/%d/",
        storage=experience_storage.private_document_storage,
        validators=[
            django.core.validators.FileExtensionValidator(
                django.conf.settings.ALLOWED_FILE_EXTENSIONS,
                message=unsupported_file_message,
            ),
            core.validators.UploadedFileContentValidator(),
        ],
        verbose_name="Файл документа",
    )

    uploaded_at = django.db.models.DateTimeField(
        auto_now_add=True,
        verbose_name="Загружен",
    )

    class Meta:
        verbose_name = "Документ опыта"
        verbose_name_plural = "Документы опыта"

    def __str__(self):
        return f"{self.title} - {self.experience.title}"


class Skill(django.db.models.Model):
    name = django.db.models.CharField(
        max_length=100,
        verbose_name="Название навыка",
    )

    experiences = django.db.models.ManyToManyField(
        Experience,
        related_name="skills",
        related_query_name="skills",
        blank=True,
    )

    class Meta:
        verbose_name = "Навык"
        verbose_name_plural = "Навыки"

    def __str__(self):
        return self.name

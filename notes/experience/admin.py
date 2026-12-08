__all__ = [
    "ExperienceDocumentInline",
    "SkillInline",
    "ExperienceAdmin",
    "ExperienceDocumentAdmin",
    "SkillAdmin",
]

import django.contrib
from django.urls import reverse
from django.utils.html import format_html

import download.tokens
import experience.forms
import experience.models


class ExperienceDocumentInline(django.contrib.admin.TabularInline):
    """Встроенное отображение документов в опыте"""

    model = experience.models.ExperienceDocument
    extra = 1
    form = experience.forms.ExperienceDocumentForm
    fields = [
        experience.models.ExperienceDocument.title.field.name,
        experience.models.ExperienceDocument.document_file.field.name,
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]
    readonly_fields = [
        "document_name",
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]

    @django.contrib.admin.display(description="Файл")
    def document_name(self, obj):
        if not obj or not obj.document_file:
            return "—"

        name = obj.document_file.name or ""
        return name.rsplit("/", 1)[-1] or name

    def get_fields(self, request, obj=None):
        # view-only staff: skip FileField (admin display_for_field → .url).
        if not self.has_change_permission(request, obj):
            return [
                experience.models.ExperienceDocument.title.field.name,
                "document_name",
                experience.models.ExperienceDocument.uploaded_at.field.name,
            ]

        return list(super().get_fields(request, obj))


class SkillInline(django.contrib.admin.TabularInline):
    """Встроенное отображение связей с навыками"""

    model = experience.models.Experience.skills.through
    extra = 1
    verbose_name = "Навык"
    verbose_name_plural = "Навыки"


@django.contrib.admin.register(experience.models.Experience)
class ExperienceAdmin(django.contrib.admin.ModelAdmin):
    """Админ-панель для модели Опыта"""

    list_display = [
        experience.models.Experience.title.field.name,
        experience.models.Experience.company.field.name,
        experience.models.Experience.experience_type.field.name,
        experience.models.Experience.card_accent.field.name,
        experience.models.Experience.start_date.field.name,
        experience.models.Experience.end_date.field.name,
        experience.models.Experience.currently_working.field.name,
        experience.models.Experience.is_active.field.name,
        experience.models.Experience.order.field.name,
    ]
    list_filter = [
        experience.models.Experience.experience_type.field.name,
        experience.models.Experience.card_accent.field.name,
        experience.models.Experience.is_active.field.name,
        experience.models.Experience.start_date.field.name,
        experience.models.Experience.currently_working.field.name,
    ]
    search_fields = [
        experience.models.Experience.title.field.name,
        experience.models.Experience.company.field.name,
        experience.models.Experience.location.field.name,
        experience.models.Experience.description.field.name,
        experience.models.Experience.highlight.field.name,
    ]
    list_editable = [
        experience.models.Experience.is_active.field.name,
        experience.models.Experience.order.field.name,
    ]
    inlines = [ExperienceDocumentInline, SkillInline]

    fieldsets = (
        (
            "Основная информация",
            {
                "fields": (
                    experience.models.Experience.title.field.name,
                    experience.models.Experience.company.field.name,
                    experience.models.Experience.location.field.name,
                    experience.models.Experience.experience_type.field.name,
                    experience.models.Experience.card_accent.field.name,
                ),
            },
        ),
        (
            "Период работы",
            {
                "fields": (
                    experience.models.Experience.start_date.field.name,
                    experience.models.Experience.end_date.field.name,
                    experience.models.Experience.currently_working.field.name,
                ),
            },
        ),
        (
            "Описание и настройки",
            {
                "fields": (
                    experience.models.Experience.highlight.field.name,
                    experience.models.Experience.description.field.name,
                    experience.models.Experience.order.field.name,
                    experience.models.Experience.is_active.field.name,
                ),
            },
        ),
    )

    def get_queryset(self, request):
        """Оптимизация запросов"""
        return (
            super()
            .get_queryset(request)
            .prefetch_related("skills", "documents")
        )


@django.contrib.admin.register(experience.models.ExperienceDocument)
class ExperienceDocumentAdmin(django.contrib.admin.ModelAdmin):
    """Админ-панель для модели Документов"""

    list_display = [
        experience.models.ExperienceDocument.title.field.name,
        experience.models.ExperienceDocument.experience.field.name,
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]
    list_filter = [
        experience.models.ExperienceDocument.uploaded_at.field.name,
        f"{experience.models.ExperienceDocument.experience.field.name}__"
        f"{experience.models.Experience.experience_type.field.name}",
    ]
    search_fields = [
        experience.models.ExperienceDocument.title.field.name,
        f"{experience.models.ExperienceDocument.experience.field.name}__"
        f"{experience.models.Experience.title.field.name}",
        f"{experience.models.ExperienceDocument.experience.field.name}__"
        f"{experience.models.Experience.company.field.name}",
    ]
    readonly_fields = [
        "current_file",
        "download_links",
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]
    fields = [
        experience.models.ExperienceDocument.experience.field.name,
        experience.models.ExperienceDocument.title.field.name,
        "current_file",
        "download_links",
        experience.models.ExperienceDocument.document_file.field.name,
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]

    @django.contrib.admin.display(description="Текущий файл")
    def current_file(self, obj):
        if not obj or not obj.document_file:
            return "—"

        name = obj.document_file.name or ""
        return name.rsplit("/", 1)[-1] or name

    @django.contrib.admin.display(description="Скачать / открыть")
    def download_links(self, obj):
        if not obj or not obj.pk or not obj.document_file:
            return "—"

        token = download.tokens.make_experience_document_token(obj.pk)
        param = download.tokens.DOWNLOAD_TOKEN_QUERY_PARAM
        download_path = reverse(
            "download:download_experience_document",
            args=[obj.pk],
        )
        view_path = reverse(
            "download:view_experience_document",
            args=[obj.pk],
        )
        return format_html(
            '<a href="{}?{}={}" target="_blank" rel="noopener">'
            "Скачать</a> · "
            '<a href="{}?{}={}" target="_blank" rel="noopener">'
            "Открыть</a>",
            download_path,
            param,
            token,
            view_path,
            param,
            token,
        )

    def get_fields(self, request, obj=None):
        fields = list(super().get_fields(request, obj))
        # view-only (Bot Operator): do not render FileField readonly
        # (django.contrib.admin.utils.display_for_field calls value.url).
        if obj is not None and not self.has_change_permission(request, obj):
            file_name = (
                experience.models.ExperienceDocument.document_file.field.name
            )
            return [name for name in fields if name != file_name]

        return fields

    def get_queryset(self, request):
        """Оптимизация запросов"""
        return (
            super()
            .get_queryset(request)
            .select_related(
                experience.models.ExperienceDocument.experience.field.name,
            )
        )


@django.contrib.admin.register(experience.models.Skill)
class SkillAdmin(django.contrib.admin.ModelAdmin):
    """Админ-панель для модели Навыков"""

    def get_experiences_count(self, obj):
        """Количество связанных опытов"""
        return obj.experiences.count()

    get_experiences_count.short_description = "Количество опытов"

    list_display = [
        experience.models.Skill.name.field.name,
        get_experiences_count.__name__,
    ]
    search_fields = [experience.models.Skill.name.field.name]
    filter_horizontal = [experience.models.Skill.experiences.field.name]

    def get_queryset(self, request):
        """Оптимизация запросов с подсчетом связанных объектов"""
        return (
            super()
            .get_queryset(request)
            .prefetch_related(experience.models.Skill.experiences.field.name)
        )

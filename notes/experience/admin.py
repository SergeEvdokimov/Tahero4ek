__all__ = [
    "ExperienceDocumentInline",
    "SkillInline",
    "ExperienceAdmin",
    "ExperienceDocumentAdmin",
    "SkillAdmin",
]

import django.contrib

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
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]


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
        experience.models.ExperienceDocument.uploaded_at.field.name,
    ]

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

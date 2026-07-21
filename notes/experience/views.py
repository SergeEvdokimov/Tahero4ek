__all__ = ["experience_list", "experience_detail"]

import django.contrib.messages
import django.core.paginator
import django.db.models
import django.shortcuts

import core.auth_utils
import experience.forms
import experience.models

VALID_TYPES = dict(experience.models.Experience.EXPERIENCE_TYPES).keys()


def experience_list(request):
    experience_type = request.GET.get("type")
    if experience_type is not None and experience_type not in VALID_TYPES:
        return django.shortcuts.redirect("experience:list")

    # Получаем базовый queryset (все активные записи)
    experiences = experience.models.Experience.objects.on_main(experience_type)

    # Создаем пагинатор для отфильтрованных записей
    paginator = django.core.paginator.Paginator(experiences, 6)
    page_number = request.GET.get("page")
    page_obj = paginator.get_page(page_number)

    # ОПТИМИЗАЦИЯ: один запрос вместо 4
    # Получаем все записи для подсчета типов
    all_experiences = experience.models.Experience.objects.filter(
        is_active=True,
    )

    # Используем агрегацию для подсчета

    type_counts = all_experiences.values("experience_type").annotate(
        count=django.db.models.Count("id"),
    )

    # Преобразуем в словарь
    active_types = {}
    for item in type_counts:
        active_types[item["experience_type"]] = item["count"]

    context = {
        "page_obj": page_obj,
        "experiences": page_obj.object_list,
        "current_type": experience_type,
        "active_types": active_types,
    }
    return django.shortcuts.render(
        request,
        "experience/experience_list.html",
        context,
    )


def experience_detail(request, pk):
    """Детальная страница опыта"""
    required_experience = django.shortcuts.get_object_or_404(
        experience.models.Experience.objects.detail(pk),
    )

    can_manage_documents = core.auth_utils.staff_may_manage_documents(request.user)

    document_form = (
        experience.forms.ExperienceDocumentForm()
        if can_manage_documents
        else None
    )

    if request.method == "POST" and can_manage_documents:
        document_form = experience.forms.ExperienceDocumentForm(
            request.POST,
            request.FILES,
        )
        if document_form.is_valid():
            document = document_form.save(commit=False)
            document.experience = required_experience
            document.save()
            django.contrib.messages.success(
                request,
                "Документ успешно добавлен!",
            )
            return django.shortcuts.redirect("experience:detail", pk=pk)

    description = required_experience.description or ""
    context = {
        "experience": required_experience,
        "document_form": document_form,
        "experience_share_data": {
            "title": (
                f"{required_experience.title} - {required_experience.company}"
            ),
            "text": description[:100],
        },
    }
    return django.shortcuts.render(
        request,
        "experience/experience_detail.html",
        context,
    )

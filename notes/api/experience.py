__all__ = [
    "ExperienceDetailView",
    "ExperienceListView",
    "serialize_document",
    "serialize_experience_card",
    "serialize_experience_detail",
    "serialize_skill",
    "should_cache_experience_list",
]

import pathlib

import django.core.cache
import django.core.paginator
import django.db.models
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from api.utils import experience_document_download_url
import experience.cache
import experience.models

EXPERIENCE_PAGE_SIZE = 6
VALID_TYPES = dict(experience.models.Experience.EXPERIENCE_TYPES)


def _parse_page_number(page) -> int:
    try:
        return int(page)
    except (TypeError, ValueError):
        return 1


def should_cache_experience_list(*, experience_type=None, page=1) -> bool:
    """Cache only page-1 list payloads (all types + each type tab)."""
    return _parse_page_number(page) == 1


def serialize_skill(skill):
    return {
        "id": skill.id,
        "name": skill.name,
    }


def serialize_experience_card(experience):
    skills = list(experience.skills.all())
    return {
        "id": experience.id,
        "title": experience.title,
        "company": experience.company,
        "location": experience.location,
        "start_date": experience.start_date,
        "end_date": experience.end_date,
        "currently_working": experience.currently_working,
        "duration_display": experience.duration_display,
        "description": experience.description,
        "highlight": experience.highlight,
        "experience_type": experience.experience_type,
        "experience_type_display": experience.get_experience_type_display(),
        "card_accent": experience.card_accent,
        "document_count": getattr(experience, "document_count", 0),
        "skills": [serialize_skill(skill) for skill in skills[:5]],
        "skills_total": len(skills),
        "url": experience.get_absolute_url(),
    }


def serialize_document(request, document):
    size = None
    filename = ""
    try:
        size = document.document_file.size
        raw_name = document.document_file.name or ""
        filename = pathlib.Path(raw_name).name
    except (FileNotFoundError, ValueError, OSError):
        size = None
        raw_name = getattr(document.document_file, "name", "") or ""
        filename = pathlib.Path(raw_name).name

    return {
        "id": document.id,
        "title": document.title,
        "uploaded_at": document.uploaded_at,
        "size": size,
        "filename": filename,
        "download_url": experience_document_download_url(request, document.id),
        "view_url": experience_document_download_url(
            request,
            document.id,
            inline=True,
        ),
    }


def serialize_experience_detail(request, experience):
    description = experience.description or ""
    return {
        "id": experience.id,
        "title": experience.title,
        "company": experience.company,
        "location": experience.location,
        "start_date": experience.start_date,
        "end_date": experience.end_date,
        "currently_working": experience.currently_working,
        "duration_display": experience.duration_display,
        "description": experience.description,
        "highlight": experience.highlight,
        "experience_type": experience.experience_type,
        "experience_type_display": experience.get_experience_type_display(),
        "card_accent": experience.card_accent,
        "created_at": experience.created_at,
        "updated_at": experience.updated_at,
        "skills": [
            serialize_skill(skill) for skill in experience.skills.all()
        ],
        "documents": [
            serialize_document(request, document)
            for document in experience.documents.all()
        ],
        "share": {
            "title": f"{experience.title} - {experience.company}",
            "text": description[:100],
        },
    }


class ExperienceListView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        experience_type = request.query_params.get("type")
        if experience_type is not None and experience_type not in VALID_TYPES:
            return Response(
                {
                    "detail": (
                        "Invalid type. Allowed: "
                        f"{', '.join(sorted(VALID_TYPES))}."
                    ),
                },
                status=status.HTTP_400_BAD_REQUEST,
            )

        page_param = request.query_params.get("page")
        cacheable = should_cache_experience_list(
            experience_type=experience_type,
            page=page_param,
        )
        cache_key = experience.cache.experience_list_cache_key(experience_type)
        if cacheable:
            cached = django.core.cache.cache.get(cache_key)
            if cached is not None:
                return Response(cached)

        experiences = experience.models.Experience.objects.on_main(
            experience_type,
        )
        paginator = django.core.paginator.Paginator(
            experiences,
            EXPERIENCE_PAGE_SIZE,
        )
        page_obj = paginator.get_page(page_param)

        type_counts = (
            experience.models.Experience.objects.filter(is_active=True)
            .values("experience_type")
            .annotate(count=django.db.models.Count("id"))
        )
        active_types = {
            item["experience_type"]: item["count"] for item in type_counts
        }

        payload = {
            "count": paginator.count,
            "page": page_obj.number,
            "page_size": EXPERIENCE_PAGE_SIZE,
            "num_pages": paginator.num_pages,
            "current_type": experience_type,
            "active_types": active_types,
            "results": [
                serialize_experience_card(item)
                for item in page_obj.object_list
            ],
        }
        if cacheable:
            django.core.cache.cache.set(
                cache_key,
                payload,
                experience.cache.EXPERIENCE_LIST_CACHE_TTL,
            )

        return Response(payload)


class ExperienceDetailView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, pk):
        required = experience.models.Experience.objects.detail(pk).first()
        if required is None:
            return Response(
                {"detail": "Not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(serialize_experience_detail(request, required))

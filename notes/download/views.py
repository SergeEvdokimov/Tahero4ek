__all__ = [
    "download_experience_document",
    "resolve_experience_document_path",
]

import logging
import mimetypes
import pathlib

import django.conf
import django.http
import django.shortcuts

import core.rate_limit
import download.tokens
import experience.models

logger = logging.getLogger(__name__)

# Anonymous downloads — soft brake against scraping (per IP).
DOWNLOAD_RATE_LIMIT = 60
DOWNLOAD_RATE_WINDOW_SECONDS = 60


def resolve_experience_document_path(document):
    """
    Resolve on-disk path under PRIVATE_MEDIA_ROOT only.

    Public MEDIA_ROOT is never used: nginx serves /media/, so a legacy
    fallback would bypass the HMAC download gate.
    """
    name = (document.document_file.name or "").replace("\\", "/")
    if not name or name.startswith("/") or ".." in name.split("/"):
        return None

    private_root = pathlib.Path(
        django.conf.settings.PRIVATE_MEDIA_ROOT,
    ).resolve()

    candidates = []
    try:
        candidates.append(
            pathlib.Path(document.document_file.path).resolve(),
        )
    except (ValueError, OSError):
        pass

    candidates.append((private_root / name).resolve())

    seen = set()
    for file_path in candidates:
        if file_path in seen:
            continue

        seen.add(file_path)
        try:
            under_private = file_path.is_relative_to(private_root)
        except (ValueError, OSError):
            continue

        if under_private and file_path.exists() and file_path.is_file():
            return file_path

    return None


def download_experience_document(request, document_id, *, inline=False):
    """
    Serve an experience document.

    Default: Content-Disposition attachment (download).
    With inline=True (view URL) or ?inline=1/true/yes: open in browser.
    """
    if core.rate_limit.rate_limit_exceeded(
        request,
        scope="download",
        limit=DOWNLOAD_RATE_LIMIT,
        window_seconds=DOWNLOAD_RATE_WINDOW_SECONDS,
    ):
        response = django.http.HttpResponse(
            "Слишком много запросов. Подождите минуту.",
            status=429,
            content_type="text/plain; charset=utf-8",
        )
        response["Retry-After"] = str(DOWNLOAD_RATE_WINDOW_SECONDS)
        return response

    token = request.GET.get(download.tokens.DOWNLOAD_TOKEN_QUERY_PARAM, "")
    if not download.tokens.verify_experience_document_token(
        document_id,
        token,
    ):
        return django.http.HttpResponseForbidden(
            "Недействительная ссылка на документ",
            content_type="text/plain; charset=utf-8",
        )

    try:
        document = django.shortcuts.get_object_or_404(
            experience.models.ExperienceDocument,
            id=document_id,
            experience__is_active=True,
        )
        file_path = resolve_experience_document_path(document)
        if file_path is None:
            logger.warning(
                "Document download blocked or missing "
                "(document_id=%s, name=%r)",
                document_id,
                document.document_file.name,
            )
            return django.http.HttpResponseNotFound("Файл документа не найден")

        extension = document.document_file.name.split(".")[-1].lower()
        if not inline:
            inline = request.GET.get("inline", "").lower() in (
                "1",
                "true",
                "yes",
            )

        content_type, _ = mimetypes.guess_type(f"file.{extension}")
        if extension == "pdf":
            content_type = "application/pdf"

        content_type = content_type or "application/octet-stream"

        # For inline viewing, omit filename so browsers rely on Content-Type
        # (some clients still download when filename= is present).
        download_name = ".".join([document.title, extension])
        response = django.http.FileResponse(
            file_path.open("rb"),
            as_attachment=not inline,
            filename="" if inline else download_name,
            content_type=content_type,
        )
        if inline:
            response["Content-Disposition"] = "inline"

        return response

    except experience.models.ExperienceDocument.DoesNotExist:
        return django.http.HttpResponseNotFound("Документ не найден")
    except django.http.Http404:
        # get_object_or_404 → Http404; keep Russian body (not Django HTML 404).
        return django.http.HttpResponseNotFound(
            "Ошибка при загрузке документа",
        )
    except Exception:
        logger.warning(
            "Unexpected error serving experience document %s",
            document_id,
            exc_info=True,
        )
        return django.http.HttpResponseNotFound(
            "Ошибка при загрузке документа",
        )

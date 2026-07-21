__all__ = []

import pathlib

import django.conf
import django.http
import django.shortcuts

import experience.models

__all__ = ["download_experience_document"]


def download_experience_document(request, document_id):
    """
    Функция для скачивания документов опыта
    """
    try:
        document = django.shortcuts.get_object_or_404(
            experience.models.ExperienceDocument,
            id=document_id,
        )
        file_path = (
            django.conf.settings.MEDIA_ROOT / document.document_file.name
        )

        # Проверка существования файла
        if not pathlib.Path(file_path).exists():
            return django.http.HttpResponseNotFound("Файл документа не найден")

        extension = document.document_file.name.split(".")[-1]

        response = django.http.FileResponse(
            file_path.open("rb"),
            as_attachment=True,
            filename=".".join([document.title, extension]),
        )

        return response

    except experience.models.ExperienceDocument.DoesNotExist:
        return django.http.HttpResponseNotFound("Документ не найден")
    except Exception:
        return django.http.HttpResponseNotFound(
            "Ошибка при загрузке документа",
        )

__all__ = [
    "TASK_LABELS",
    "STATUS_LABELS",
    "HumanCeleryTasksBackend",
    "parse_jsonish",
    "task_display_name",
    "status_display_name",
    "enrich_task",
]

import ast
import json

from dj_celery_panel.celery_utils.tasks import (
    CeleryTasksDjangoCeleryResultsBackend,
    TaskDetailPage,
    TaskListPage,
)

TASK_LABELS = {
    "chess.tasks.generate_game_description": ("GigaChat: описание партии"),
    "celery.backend_cleanup": "Очистка старых результатов Celery",
}

STATUS_LABELS = {
    "SUCCESS": "Готово",
    "FAILURE": "Ошибка",
    "PENDING": "В очереди",
    "STARTED": "Выполняется",
    "RETRY": "Повтор",
    "REVOKED": "Отменена",
    "RECEIVED": "Принята",
}


def parse_jsonish(raw):
    if raw in (None, "", "null"):
        return None

    if not isinstance(raw, str):
        return raw

    text = raw.strip()
    for loader in (json.loads, ast.literal_eval):
        try:
            value = loader(text)
        except (TypeError, ValueError, json.JSONDecodeError, SyntaxError):
            continue

        if isinstance(value, str):
            nested = parse_jsonish(value)
            return value if nested is None else nested

        return value

    return raw


def task_display_name(task_name):
    name = (task_name or "").strip()
    if not name:
        return "Неизвестная задача"

    return TASK_LABELS.get(name, name.split(".")[-1])


def status_display_name(status):
    key = (status or "").strip().upper()
    return STATUS_LABELS.get(key, status or "—")


def _game_id_from_payload(args, kwargs):
    if isinstance(args, (list, tuple)) and args:
        try:
            return int(args[0])
        except (TypeError, ValueError):
            pass

    if isinstance(kwargs, dict) and kwargs.get("game_id") is not None:
        try:
            return int(kwargs["game_id"])
        except (TypeError, ValueError):
            return None

    return None


def _load_games(game_ids):
    if not game_ids:
        return {}

    import chess.models

    games = chess.models.SpecialGame.objects.filter(pk__in=game_ids)
    return {game.pk: game for game in games}


def _subject_for_game(game, game_id):
    if game is None:
        return f"Игра #{game_id}" if game_id else ""

    title = (game.title or "").strip()
    slug = (game.slug or "").strip()
    if title and slug:
        return f"{title} ({slug})"

    return title or slug or f"Игра #{game.pk}"


def _result_summary(task, game):
    status = (task.get("status") or "").upper()
    if status == "FAILURE":
        if game is not None and (game.description_error or "").strip():
            return game.description_error.strip()

        result = task.get("result")
        if result:
            return str(result)[:180]

        return "Задача завершилась с ошибкой"

    if game is not None and (game.description or "").strip():
        text = game.description.strip()
        if len(text) > 140:
            return text[:137] + "…"

        return text

    if status == "SUCCESS":
        return "Выполнено"

    if status in {"PENDING", "STARTED", "RETRY"}:
        return "Ещё нет результата"

    return ""


def enrich_task(task, games=None):
    games = games or {}
    args = parse_jsonish(task.get("args"))
    kwargs = parse_jsonish(task.get("kwargs"))
    if not isinstance(kwargs, dict):
        kwargs = {}

    game_id = _game_id_from_payload(args, kwargs)
    game = games.get(game_id)
    worker = (task.get("worker") or "").strip()
    if worker.startswith("celery@"):
        worker_label = "воркер"
    else:
        worker_label = worker or "—"

    enriched = dict(task)
    enriched["display_name"] = task_display_name(task.get("name"))
    enriched["subject"] = _subject_for_game(game, game_id)
    enriched["status_label"] = status_display_name(task.get("status"))
    enriched["worker_label"] = worker_label
    enriched["result_summary"] = _result_summary(task, game)
    enriched["short_id"] = str(task.get("id") or "")[:8]
    if game is not None:
        enriched["game_admin_id"] = game.pk

    return enriched


class HumanCeleryTasksBackend(CeleryTasksDjangoCeleryResultsBackend):
    BACKEND_DESCRIPTION = "История задач с названиями партий"
    DATA_SOURCE = "Django Database (django-celery-results)"

    def get_tasks(
        self,
        search_query=None,
        page=1,
        per_page=50,
        filter_type=None,
    ):
        page_data = super().get_tasks(
            search_query=search_query,
            page=page,
            per_page=per_page,
            filter_type=filter_type,
        )
        game_ids = []
        for task in page_data.tasks:
            args = parse_jsonish(task.get("args"))
            kwargs = parse_jsonish(task.get("kwargs"))
            if not isinstance(kwargs, dict):
                kwargs = {}

            game_id = _game_id_from_payload(args, kwargs)
            if game_id:
                game_ids.append(game_id)

        games = _load_games(game_ids)
        tasks = [enrich_task(task, games) for task in page_data.tasks]
        return TaskListPage(
            tasks=tasks,
            total_count=page_data.total_count,
            page=page_data.page,
            per_page=page_data.per_page,
            total_pages=page_data.total_pages,
            has_previous=page_data.has_previous,
            has_next=page_data.has_next,
            previous_page=page_data.previous_page,
            next_page=page_data.next_page,
            error=page_data.error,
        )

    def get_task_detail(self, task_id):
        detail = super().get_task_detail(task_id)
        if detail.task is None:
            return detail

        args = parse_jsonish(detail.task.get("args"))
        kwargs = parse_jsonish(detail.task.get("kwargs"))
        if not isinstance(kwargs, dict):
            kwargs = {}

        game_id = _game_id_from_payload(args, kwargs)
        games = _load_games([game_id] if game_id else [])
        return TaskDetailPage(
            task=enrich_task(detail.task, games),
            error=detail.error,
        )

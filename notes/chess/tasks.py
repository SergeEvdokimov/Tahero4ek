__all__ = [
    "analyze_game_risk",
    "generate_game_description",
    "run_sergebot_dry_run",
    "schedule_description_generation",
    "schedule_risk_analysis",
]

import logging

from celery import shared_task
from django.contrib.auth.models import User
from django.db import transaction

import chess.description_ai
import chess.description_quota
import chess.models
from chess.risk_tasks import analyze_game_risk, schedule_risk_analysis

logger = logging.getLogger(__name__)


def _mark_failed(game, message):
    game.description_status = chess.models.SpecialGame.DescriptionStatus.FAILED
    game.description_error = (message or "Ошибка генерации")[:250]
    game.save(
        update_fields=[
            "description_status",
            "description_error",
            "updated_at",
        ],
    )
    chess.description_quota.notify_ai_description_failed(
        game,
        game.description_error,
    )


def _reserve_retry_quota(quota_user_id):
    """Spend another AI slot before a GigaChat retry. False → stop retrying."""
    if not quota_user_id:
        return False

    try:
        user = User.objects.get(pk=quota_user_id)
    except User.DoesNotExist:
        return False

    try:
        chess.description_quota.reserve_ai_description_quota(user)
    except chess.description_quota.AiDescriptionQuotaExceeded:
        return False

    return True


def schedule_description_generation(game, *, quota_user_id=None):
    """
    Queue GigaChat only when the public description is still empty.

    Returns True if a task was scheduled.
    """
    if (game.description or "").strip():
        return False

    pending = chess.models.SpecialGame.DescriptionStatus.PENDING
    running = chess.models.SpecialGame.DescriptionStatus.RUNNING
    if game.description_status in {pending, running}:
        return False

    game.description_status = pending
    game.description_error = ""
    game.save(
        update_fields=[
            "description_status",
            "description_error",
            "updated_at",
        ],
    )
    game_id = game.pk
    lichess_id = game.lichess_id

    def _enqueue_description():
        try:
            generate_game_description.delay(
                game_id,
                quota_user_id=quota_user_id,
            )
        except Exception:
            logger.exception(
                "Failed to enqueue description task for %s",
                lichess_id or game_id,
            )
            chess.models.SpecialGame.objects.filter(pk=game_id).update(
                description_status=(
                    chess.models.SpecialGame.DescriptionStatus.FAILED
                ),
                description_error="Не удалось поставить задачу в очередь",
            )
            failed = chess.models.SpecialGame.objects.filter(
                pk=game_id,
            ).first()
            if failed is not None:
                chess.description_quota.notify_ai_description_failed(
                    failed,
                    "Не удалось поставить задачу в очередь",
                )

    transaction.on_commit(_enqueue_description)
    return True


@shared_task(
    bind=True,
    max_retries=3,
    default_retry_delay=12,
)
def generate_game_description(
    self,
    game_id,
    seed="",
    quota_user_id=None,
):
    """
    Generate a game description via GigaChat when the field is empty.

    ``seed`` is accepted only so in-flight broker messages from the
    previous signature still deserialize.
    """
    try:
        game = chess.models.SpecialGame.objects.get(pk=game_id)
    except chess.models.SpecialGame.DoesNotExist:
        logger.warning("Description task: game %s not found", game_id)
        return

    if (game.description or seed or "").strip():
        if (
            game.description_status
            != chess.models.SpecialGame.DescriptionStatus.DONE
        ):
            game.description_status = (
                chess.models.SpecialGame.DescriptionStatus.DONE
            )
            game.description_error = ""
            game.save(
                update_fields=[
                    "description_status",
                    "description_error",
                    "updated_at",
                ],
            )

        logger.info(
            "Skip GigaChat: game %s already has a description",
            game_id,
        )
        return

    game.description_status = (
        chess.models.SpecialGame.DescriptionStatus.RUNNING
    )
    game.description_error = ""
    game.save(
        update_fields=[
            "description_status",
            "description_error",
            "updated_at",
        ],
    )

    try:
        text = chess.description_ai.generate_description_text(
            game,
            seed="",
        )
    except chess.description_ai.DescriptionAIRetryableError as exc:
        logger.warning(
            "Retryable description error for game %s (try %s): %s",
            game_id,
            self.request.retries,
            exc,
        )
        if self.request.retries >= self.max_retries:
            _mark_failed(
                game,
                "AI API недоступен после повторов "
                "(сеть/квота). Проверь egress GigaChat.",
            )
            return

        if quota_user_id and not _reserve_retry_quota(quota_user_id):
            _mark_failed(
                game,
                "Лимит AI-описаний исчерпан на повторе.",
            )
            return

        raise self.retry(exc=exc) from exc
    except chess.description_ai.DescriptionAIError as exc:
        logger.warning(
            "Description generation failed for game %s: %s",
            game_id,
            exc,
        )
        _mark_failed(game, str(exc))
        return
    except Exception:
        logger.exception(
            "Unexpected description error for game %s",
            game_id,
        )
        _mark_failed(game, "Непредвиденная ошибка генерации.")
        return

    game.description = text
    game.description_status = chess.models.SpecialGame.DescriptionStatus.DONE
    game.description_error = ""
    game.save(
        update_fields=[
            "description",
            "description_status",
            "description_error",
            "updated_at",
        ],
    )


@shared_task(name="chess.run_sergebot_dry_run", ignore_result=True)
def run_sergebot_dry_run(job_id: int) -> None:
    """Wave-1 SergeBot dry-run: path/dataset snapshot with progress updates."""
    import chess.sergebot_retrain

    try:
        chess.sergebot_retrain.run_dry_run_job(job_id)
    except Exception:
        logger.exception("SergeBot dry-run failed for job %s", job_id)

__all__ = ["analyze_game_risk", "schedule_risk_analysis"]

import logging

from celery import shared_task
from django.db import transaction
from django.utils import timezone

import chess.models
import chess.risk_config
import chess.risk_models
import chess.risk_service

logger = logging.getLogger(__name__)


def schedule_risk_analysis(game) -> bool:
    """Create/refresh analysis row and enqueue post-game analysis."""
    if not chess.risk_config.analysis_enabled():
        return False

    # Prefer PGN clocks/tags over a stale DB time_control before queueing.
    if (getattr(game, "pgn", None) or "").strip():
        chess.risk_service.sync_time_control_from_pgn(game, game.pgn)

    if not chess.risk_service.is_supported_game(game):
        return False

    analysis, _created = (
        chess.risk_models.ChessRiskAnalysis.objects.get_or_create(
            game=game,
            defaults={
                "status": chess.risk_models.ChessRiskAnalysis.Status.PENDING,
                "model_version": chess.risk_config.MODEL_VERSION,
                "threshold_cp": chess.risk_config.SERIOUS_MISTAKE_THRESHOLD_CP,
            },
        )
    )

    if analysis.status == chess.risk_models.ChessRiskAnalysis.Status.RUNNING:
        return False

    analysis.status = chess.risk_models.ChessRiskAnalysis.Status.PENDING
    analysis.model_version = chess.risk_config.MODEL_VERSION
    analysis.threshold_cp = chess.risk_config.SERIOUS_MISTAKE_THRESHOLD_CP
    analysis.error = ""
    analysis.started_at = None
    analysis.finished_at = None
    analysis.save(
        update_fields=[
            "status",
            "model_version",
            "threshold_cp",
            "error",
            "started_at",
            "finished_at",
            "updated_at",
        ],
    )

    game_id = game.pk

    def _enqueue() -> None:
        try:
            analyze_game_risk.delay(game_id)
        except Exception:
            logger.exception(
                "Failed to enqueue chess risk analysis for game=%s",
                game_id,
            )
            chess.risk_models.ChessRiskAnalysis.objects.filter(
                game_id=game_id,
            ).update(
                status=chess.risk_models.ChessRiskAnalysis.Status.FAILED,
                error="Не удалось поставить ML-анализ в очередь",
                finished_at=timezone.now(),
            )

    transaction.on_commit(_enqueue)
    return True


def _abandon_unsupported_analysis(game, analysis=None) -> None:
    """Drop ML rows for games that are not Rapid/Blitz after PGN sync."""
    if analysis is not None:
        analysis.delete()
    else:
        chess.risk_models.ChessRiskAnalysis.objects.filter(game=game).delete()

    logger.info(
        "Risk analysis skipped for unsupported game=%s time_control=%s",
        game.pk,
        game.time_control,
    )


@shared_task(bind=True, max_retries=1, default_retry_delay=20)
def analyze_game_risk(self, game_id: int):
    try:
        game = chess.models.SpecialGame.objects.get(pk=game_id)
    except chess.models.SpecialGame.DoesNotExist:
        logger.warning("Risk analysis task: game=%s not found", game_id)
        return

    if not chess.risk_config.analysis_enabled():
        logger.info("Risk analysis disabled; skip game=%s", game_id)
        return

    analysis, _created = (
        chess.risk_models.ChessRiskAnalysis.objects.get_or_create(
            game=game,
            defaults={
                "model_version": chess.risk_config.MODEL_VERSION,
                "threshold_cp": chess.risk_config.SERIOUS_MISTAKE_THRESHOLD_CP,
            },
        )
    )
    analysis.status = chess.risk_models.ChessRiskAnalysis.Status.RUNNING
    analysis.error = ""
    analysis.started_at = timezone.now()
    analysis.finished_at = None
    analysis.save(
        update_fields=[
            "status",
            "error",
            "started_at",
            "finished_at",
            "updated_at",
        ],
    )

    pgn = ""
    try:
        pgn = chess.risk_service.fetch_analysis_pgn(game.lichess_id)
        chess.risk_service.sync_time_control_from_pgn(game, pgn)
        if not chess.risk_service.is_supported_game(game):
            _abandon_unsupported_analysis(game, analysis)
            return

        payload = chess.risk_service.run_runtime_analysis(game, pgn=pgn)
    except chess.risk_service.ChessRiskAnalysisError as exc:
        message = str(exc).strip() or "ML-анализ завершился с ошибкой"
        # Runtime rejects bullet/classical even if DB still says blitz.
        if "unsupported time control" in message.lower():
            try:
                if pgn:
                    chess.risk_service.sync_time_control_from_pgn(game, pgn)
            except Exception:
                logger.exception(
                    "Failed to sync time_control after unsupported runtime "
                    "for game=%s",
                    game_id,
                )

            _abandon_unsupported_analysis(game, analysis)
            return

        logger.warning(
            "Risk analysis failed for game=%s: %s",
            game_id,
            message,
        )

        # Retry network/timeouts once; other runtime errors fail after budget.
        if self.request.retries < self.max_retries and (
            "fetch" in message.lower()
            or "timed out" in message.lower()
            or "timeout" in message.lower()
        ):
            raise self.retry(exc=exc) from exc

        analysis.status = chess.risk_models.ChessRiskAnalysis.Status.FAILED
        analysis.error = message[:250]
        analysis.finished_at = timezone.now()
        analysis.save(
            update_fields=["status", "error", "finished_at", "updated_at"],
        )
        return
    except Exception:
        logger.exception("Unexpected risk analysis error for game=%s", game_id)
        analysis.status = chess.risk_models.ChessRiskAnalysis.Status.FAILED
        analysis.error = "Непредвиденная ошибка ML-анализа"
        analysis.finished_at = timezone.now()
        analysis.save(
            update_fields=["status", "error", "finished_at", "updated_at"],
        )
        return

    analysis.status = chess.risk_models.ChessRiskAnalysis.Status.DONE
    analysis.model_version = str(
        payload.get("model_version") or chess.risk_config.MODEL_VERSION,
    )
    analysis.threshold_cp = int(
        payload.get("threshold_cp")
        or chess.risk_config.SERIOUS_MISTAKE_THRESHOLD_CP,
    )
    analysis.payload = payload
    analysis.error = ""
    analysis.finished_at = timezone.now()
    analysis.save(
        update_fields=[
            "status",
            "model_version",
            "threshold_cp",
            "payload",
            "error",
            "finished_at",
            "updated_at",
        ],
    )

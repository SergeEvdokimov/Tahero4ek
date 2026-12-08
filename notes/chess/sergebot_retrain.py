"""SergeBot retrain orchestration (wave 1: dry-run progress only)."""

from __future__ import annotations

__all__ = [
    "ACTIVE_STATUSES",
    "RetrainBusyError",
    "append_job_log",
    "job_to_dict",
    "latest_job",
    "run_dry_run_job",
    "start_dry_run_job",
]

from django.db import transaction
from django.utils import timezone

import chess.models
import chess.sergebot_ops_stats

ACTIVE_STATUSES = (
    chess.models.SergeBotRetrainJob.Status.QUEUED,
    chess.models.SergeBotRetrainJob.Status.RUNNING,
)


class RetrainBusyError(Exception):
    """Another SergeBot job is already queued or running."""


def latest_job():
    return chess.models.SergeBotRetrainJob.objects.order_by(
        "-created_at",
    ).first()


def job_to_dict(job) -> dict:
    if job is None:
        return {
            "available": True,
            "active": False,
            "job": None,
            "note": (
                "Wave 1: dry-run checks dataset/model paths and records a "
                "snapshot. Full fetch/train comes later."
            ),
        }

    active = job.status in ACTIVE_STATUSES
    return {
        "available": True,
        "active": active,
        "note": (
            "Wave 1: dry-run checks dataset/model paths and records a "
            "snapshot. Full fetch/train comes later."
        ),
        "job": {
            "id": job.pk,
            "kind": job.kind,
            "status": job.status,
            "stage": job.stage,
            "progress_pct": job.progress_pct,
            "message": job.message,
            "log_text": job.log_text,
            "result_json": job.result_json or {},
            "error": job.error,
            "created_at": (
                job.created_at.isoformat() if job.created_at else None
            ),
            "started_at": (
                job.started_at.isoformat() if job.started_at else None
            ),
            "finished_at": (
                job.finished_at.isoformat() if job.finished_at else None
            ),
            "created_by": (
                job.created_by.username if job.created_by_id else None
            ),
        },
    }


def append_job_log(job, line: str) -> None:
    stamp = timezone.now().strftime("%H:%M:%S")
    entry = f"[{stamp}] {line}"
    existing = (job.log_text or "").rstrip()
    job.log_text = f"{existing}\n{entry}".strip() + "\n"
    job.save(update_fields=["log_text"])


def _set_progress(job, *, stage: str, progress_pct: int, message: str) -> None:
    job.stage = stage
    job.progress_pct = max(0, min(int(progress_pct), 100))
    job.message = message[:255]
    job.save(update_fields=["stage", "progress_pct", "message"])
    append_job_log(job, f"{stage}: {message}")


def start_dry_run_job(*, user=None):
    """
    Queue a wave-1 dry-run job. Raises RetrainBusyError if one is active.
    """
    with transaction.atomic():
        if (
            chess.models.SergeBotRetrainJob.objects.select_for_update()
            .filter(status__in=ACTIVE_STATUSES)
            .exists()
        ):
            raise RetrainBusyError("SergeBot job already running")

        job = chess.models.SergeBotRetrainJob.objects.create(
            kind=chess.models.SergeBotRetrainJob.Kind.DRY_RUN,
            status=chess.models.SergeBotRetrainJob.Status.QUEUED,
            stage="queued",
            progress_pct=0,
            message="Queued dry-run",
            created_by=(
                user if getattr(user, "is_authenticated", False) else None
            ),
        )
        append_job_log(job, "Job created (dry_run)")

    from chess.tasks import run_sergebot_dry_run

    run_sergebot_dry_run.delay(job.pk)
    return job


def run_dry_run_job(job_id: int) -> dict:
    """Execute wave-1 dry-run stages and persist progress."""
    job = chess.models.SergeBotRetrainJob.objects.get(pk=job_id)
    if job.status == chess.models.SergeBotRetrainJob.Status.SUCCEEDED:
        return job_to_dict(job)

    job.status = chess.models.SergeBotRetrainJob.Status.RUNNING
    job.started_at = timezone.now()
    job.save(update_fields=["status", "started_at"])

    try:
        _set_progress(
            job,
            stage="checking_paths",
            progress_pct=15,
            message="Checking PGN / CSV / model bundle paths",
        )
        root = chess.sergebot_ops_stats.repo_root()
        runtime_cbm = (
            chess.sergebot_ops_stats.runtime_model_dir() / "catboost.cbm"
        )
        paths = {
            "pgn": (root / "ml" / "data" / "raw" / "serge2k7.pgn").is_file(),
            "stockfish_moves": (
                root / "ml" / "data" / "processed" / "stockfish_moves.csv"
            ).is_file(),
            "candidates": (
                root / "ml" / "data" / "processed" / "sergebot_candidates.csv"
            ).is_file(),
            "artifacts_catboost": (
                root / "ml" / "artifacts" / "sergebot_v1" / "catboost.cbm"
            ).is_file(),
            "deploy_catboost": (
                root / "ml" / "deploy" / "sergebot_v1" / "catboost.cbm"
            ).is_file(),
            "runtime_catboost": runtime_cbm.is_file(),
        }
        path_bits = [
            f"{key}={'yes' if ok else 'no'}" for key, ok in paths.items()
        ]
        append_job_log(job, "paths: " + ", ".join(path_bits))

        _set_progress(
            job,
            stage="scanning_dataset",
            progress_pct=55,
            message="Scanning dataset time-control mix",
        )
        chess.sergebot_ops_stats.clear_sergebot_ops_stats_cache()
        stats = chess.sergebot_ops_stats.collect_sergebot_ops_stats(
            use_cache=False,
        )
        dataset = stats.get("dataset") or {}
        by_tc = dataset.get("by_time_control") or {}
        summary_tc = {
            tc: {
                "games": (by_tc.get(tc) or {}).get("games"),
                "moves": (by_tc.get(tc) or {}).get("moves"),
            }
            for tc in ("bullet", "blitz", "rapid")
        }
        append_job_log(
            job,
            (
                f"dataset games={dataset.get('games')} "
                f"moves={dataset.get('move_rows')} "
                f"available={dataset.get('available')}"
            ),
        )

        _set_progress(
            job,
            stage="reading_model",
            progress_pct=85,
            message="Reading model bundle / metrics",
        )
        model = stats.get("model") or {}
        metrics = model.get("metrics") or {}
        append_job_log(
            job,
            (
                f"model bundle={model.get('bundle')} "
                f"top1={metrics.get('test_top1')}"
            ),
        )

        result = {
            "wave": 1,
            "kind": "dry_run",
            "paths": paths,
            "dataset": {
                "available": dataset.get("available"),
                "games": dataset.get("games"),
                "move_rows": dataset.get("move_rows"),
                "by_time_control": summary_tc,
            },
            "model": {
                "bundle": model.get("bundle"),
                "has_catboost": model.get("has_catboost"),
                "test_top1": metrics.get("test_top1"),
            },
        }
        job.result_json = result
        job.status = chess.models.SergeBotRetrainJob.Status.SUCCEEDED
        job.finished_at = timezone.now()
        job.stage = "done"
        job.progress_pct = 100
        job.message = "Dry-run finished"
        job.error = ""
        job.save(
            update_fields=[
                "result_json",
                "status",
                "finished_at",
                "stage",
                "progress_pct",
                "message",
                "error",
            ],
        )
        append_job_log(job, "Dry-run succeeded")
        return job_to_dict(job)
    except Exception as exc:  # noqa: BLE001 - persist any worker failure
        job.status = chess.models.SergeBotRetrainJob.Status.FAILED
        job.finished_at = timezone.now()
        job.stage = "failed"
        job.message = "Dry-run failed"
        job.error = str(exc)[:2000]
        job.save(
            update_fields=[
                "status",
                "finished_at",
                "stage",
                "message",
                "error",
            ],
        )
        append_job_log(job, f"FAILED: {exc}")
        raise

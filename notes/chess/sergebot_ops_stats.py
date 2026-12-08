"""Read-only SergeBot ops stats (wave 0: no retrain)."""

from __future__ import annotations

__all__ = [
    "DEFAULT_CACHE_SECONDS",
    "DEFAULT_RUNTIME_MODEL_DIR",
    "clear_sergebot_ops_stats_cache",
    "collect_sergebot_ops_stats",
    "model_bundle_candidates",
    "repo_root",
    "runtime_model_dir",
]

import csv
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import time
from typing import Any

from django.conf import settings
from django.utils import timezone as django_timezone

import chess.sergebot_config

DEFAULT_CACHE_SECONDS = 120
# Bind-mount target shared with the sergebot service.
DEFAULT_RUNTIME_MODEL_DIR = Path("/opt/sergebot-models/v1")


def runtime_model_dir() -> Path:
    """Deployed model dir visible inside Docker (web/sergebot)."""
    raw = (os.environ.get("CHESS_SERGEBOT_MODEL_DIR") or "").strip()
    if raw:
        return Path(raw)

    return DEFAULT_RUNTIME_MODEL_DIR


def model_bundle_candidates(base: Path) -> list[tuple[str, Path]]:
    """
    Ordered (kind, dir) pairs to search for catboost.cbm.

    Prefer local training artifacts, then the runtime mount used in Docker,
    then the monorepo deploy/ path (dev machines).
    """
    artifacts = base / "ml" / "artifacts" / "sergebot_v1"
    deploy = base / "ml" / "deploy" / "sergebot_v1"
    runtime = runtime_model_dir()

    ordered: list[tuple[str, Path]] = [
        ("artifacts", artifacts),
        ("runtime", runtime),
        ("deploy", deploy),
    ]
    seen: set[Path] = set()
    unique: list[tuple[str, Path]] = []
    for kind, directory in ordered:
        try:
            key = directory.resolve()
        except OSError:
            key = directory

        if key in seen:
            continue

        seen.add(key)
        unique.append((kind, directory))

    return unique


_CACHE: dict[str, Any] = {"expires_at": 0.0, "payload": None}


def repo_root() -> Path:
    """Monorepo root (parent of the Django project package)."""
    return Path(settings.BASE_DIR).resolve().parent


def clear_sergebot_ops_stats_cache() -> None:
    _CACHE["expires_at"] = 0.0
    _CACHE["payload"] = None


def _iso_mtime(path: Path) -> str | None:
    if not path.is_file():
        return None

    return datetime.fromtimestamp(
        path.stat().st_mtime,
        tz=timezone.utc,
    ).isoformat()


def _file_info(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {
            "available": False,
            "size_bytes": 0,
            "mtime": None,
        }

    stat = path.stat()
    return {
        "available": True,
        "size_bytes": int(stat.st_size),
        "mtime": datetime.fromtimestamp(
            stat.st_mtime,
            tz=timezone.utc,
        ).isoformat(),
    }


def _count_moves_by_time_control(path: Path) -> dict[str, Any]:
    """Stream stockfish_moves.csv → games/moves per time control."""
    by_tc: dict[str, dict[str, Any]] = {
        tc: {"games": 0, "moves": 0, "_ids": set()}
        for tc in chess.sergebot_config.TIME_CONTROL_ORDER
    }
    other_moves = 0
    total_moves = 0

    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            total_moves += 1
            tc = str(row.get("time_control") or "").strip().lower()
            game_id = str(row.get("game_id") or "").strip()
            bucket = by_tc.get(tc)
            if bucket is None:
                other_moves += 1
                continue

            bucket["moves"] += 1
            if game_id:
                bucket["_ids"].add(game_id)

    by_time_control = {}
    total_games = 0
    for tc in chess.sergebot_config.TIME_CONTROL_ORDER:
        ids = by_tc[tc].pop("_ids")
        games = len(ids)
        total_games += games
        by_time_control[tc] = {
            "label": chess.sergebot_config.TIME_CONTROL_LABELS[tc],
            "games": games,
            "moves": by_tc[tc]["moves"],
        }

    return {
        "available": True,
        "move_rows": total_moves,
        "games": total_games,
        "other_moves": other_moves,
        "by_time_control": by_time_control,
        **_file_info(path),
    }


def _count_candidate_rows(path: Path) -> dict[str, Any]:
    info = _file_info(path)
    if not info["available"]:
        return {**info, "rows": 0}

    # Header + data rows; cheap line count without unique game_id:ply.
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = max(sum(1 for _ in handle) - 1, 0)

    return {**info, "rows": rows}


def _opening_book_summary(path: Path) -> dict[str, Any]:
    info = _file_info(path)
    if not info["available"]:
        return {**info, "entries": 0, "by_time_control": {}}

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {
            **info,
            "entries": 0,
            "by_time_control": {},
            "parse_error": True,
        }

    if not isinstance(raw, dict):
        return {
            **info,
            "entries": 0,
            "by_time_control": {},
            "parse_error": True,
        }

    by_tc = dict.fromkeys(chess.sergebot_config.TIME_CONTROL_ORDER, 0)
    any_entries = 0
    for key in raw:
        text = str(key)
        if "|" not in text:
            continue

        prefix, _sep, _rest = text.partition("|")
        prefix = prefix.strip().lower()
        if prefix == "any":
            any_entries += 1
        elif prefix in by_tc:
            by_tc[prefix] += 1

    return {
        **info,
        "entries": len(raw),
        "any_entries": any_entries,
        "by_time_control": {
            tc: {
                "label": chess.sergebot_config.TIME_CONTROL_LABELS[tc],
                "entries": by_tc[tc],
            }
            for tc in chess.sergebot_config.TIME_CONTROL_ORDER
        },
    }


def _load_metrics(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None

    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None

    if not isinstance(data, dict):
        return None

    ranking = (
        data.get("ranking") if isinstance(data.get("ranking"), dict) else {}
    )
    test = ranking.get("test") if isinstance(ranking.get("test"), dict) else {}
    recall = (
        data.get("candidate_recall")
        if isinstance(data.get("candidate_recall"), dict)
        else {}
    )
    games = data.get("games") if isinstance(data.get("games"), dict) else {}

    def _f(value: Any) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            return None

    def _i(value: Any) -> int | None:
        try:
            return int(value)
        except (TypeError, ValueError):
            return None

    return {
        "test_top1": _f(test.get("top1_accuracy")),
        "test_top3": _f(test.get("top3_accuracy")),
        "test_mrr": _f(test.get("mrr")),
        "engine_test_top1": _f(test.get("engine_top1_accuracy")),
        "candidate_recall_test": _f(recall.get("test")),
        "games_train": _i(games.get("train")),
        "games_val": _i(games.get("val")),
        "games_test": _i(games.get("test")),
        "best_iteration": _i(data.get("best_iteration")),
    }


def _pick_model_bundle(base: Path) -> dict[str, Any]:
    """Pick the first readable CatBoost bundle from candidate directories."""
    candidates = model_bundle_candidates(base)
    chosen_kind = "missing"
    chosen_dir = candidates[0][1] if candidates else base
    for kind, directory in candidates:
        if (directory / "catboost.cbm").is_file():
            chosen_kind = kind
            chosen_dir = directory
            break

    catboost = chosen_dir / "catboost.cbm"
    schema = chosen_dir / "schema.json"
    book = chosen_dir / "opening_book.json"
    metrics_path = chosen_dir / "metrics.json"
    # metrics often live only under artifacts; fall back across candidates
    if not metrics_path.is_file():
        for _kind, directory in candidates:
            alt = directory / "metrics.json"
            if alt.is_file():
                metrics_path = alt
                break

    return {
        "bundle": chosen_kind,
        "has_catboost": catboost.is_file(),
        "has_schema": schema.is_file(),
        "has_opening_book": book.is_file(),
        "has_metrics": metrics_path.is_file(),
        "catboost": _file_info(catboost),
        "schema": _file_info(schema),
        "opening_book": _opening_book_summary(book),
        "metrics": _load_metrics(metrics_path),
        "metrics_mtime": _iso_mtime(metrics_path),
    }


def collect_sergebot_ops_stats(
    *,
    root: Path | None = None,
    cache_seconds: int = DEFAULT_CACHE_SECONDS,
    use_cache: bool = True,
) -> dict[str, Any]:
    """
    Snapshot for staff ops: dataset TC mix, model bundle, metrics.

    No retrain / mutation. Heavy CSV scan is cached briefly.
    """
    now = time.monotonic()
    if use_cache and cache_seconds > 0 and _CACHE["payload"] is not None:
        if now < float(_CACHE["expires_at"]):
            return _CACHE["payload"]

    base = Path(root) if root is not None else repo_root()
    moves_csv = base / "ml" / "data" / "processed" / "stockfish_moves.csv"
    candidates_csv = (
        base / "ml" / "data" / "processed" / "sergebot_candidates.csv"
    )
    pgn_path = base / "ml" / "data" / "raw" / "serge2k7.pgn"
    if moves_csv.is_file():
        dataset = _count_moves_by_time_control(moves_csv)
        dataset["relative_path"] = "ml/data/processed/stockfish_moves.csv"
    else:
        dataset = {
            "available": False,
            "relative_path": "ml/data/processed/stockfish_moves.csv",
            "move_rows": 0,
            "games": 0,
            "other_moves": 0,
            "by_time_control": {
                tc: {
                    "label": chess.sergebot_config.TIME_CONTROL_LABELS[tc],
                    "games": 0,
                    "moves": 0,
                }
                for tc in chess.sergebot_config.TIME_CONTROL_ORDER
            },
            "size_bytes": 0,
            "mtime": None,
        }

    payload = {
        "checked_at": django_timezone.now(),
        "enabled": chess.sergebot_config.enabled(),
        "source_version": chess.sergebot_config.SOURCE_VERSION,
        "dataset": dataset,
        "pgn": {
            "relative_path": "ml/data/raw/serge2k7.pgn",
            **_file_info(pgn_path),
        },
        "candidates": {
            "relative_path": "ml/data/processed/sergebot_candidates.csv",
            **_count_candidate_rows(candidates_csv),
        },
        "model": _pick_model_bundle(base),
        "retrain": {
            "available": False,
            "status": "not_implemented",
            "note": "Wave 0: read-only stats. Retrain button comes later.",
        },
    }

    if use_cache and cache_seconds > 0:
        _CACHE["payload"] = payload
        _CACHE["expires_at"] = now + cache_seconds

    return payload

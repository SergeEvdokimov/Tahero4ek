__all__ = [
    "ANALYSIS_PGN_MAX_BYTES",
    "ANALYSIS_PGN_TIMEOUT_SECONDS",
    "ChessRiskAnalysisError",
    "USER_AGENT",
    "fetch_analysis_pgn",
    "is_supported_game",
    "run_runtime_analysis",
    "sync_time_control_from_pgn",
]

import json
import logging
import os
from pathlib import Path
import subprocess
import urllib.error
import urllib.request

from django.conf import settings

import chess.lichess_import
import chess.models
import chess.risk_config

logger = logging.getLogger(__name__)

ANALYSIS_PGN_TIMEOUT_SECONDS = 25
ANALYSIS_PGN_MAX_BYTES = 512 * 1024
USER_AGENT = "notes-portfolio/1.0 (+https://tahero4ek.ru)"


class ChessRiskAnalysisError(Exception):
    pass


def is_supported_game(game) -> bool:
    return bool(
        game.platform == chess.models.ChessRating.Platform.LICHESS
        and game.time_control
        in {
            chess.models.ChessRating.TimeControl.BLITZ,
            chess.models.ChessRating.TimeControl.RAPID,
        }
        and (game.lichess_id or "").strip(),
    )


def sync_time_control_from_pgn(game, pgn: str) -> str:
    """Align ``SpecialGame.time_control`` with PGN tags (clocks win)."""
    tags = chess.lichess_import.parse_pgn_tags(pgn or "")
    inferred = chess.lichess_import.infer_time_control_from_tags(tags)
    if game.time_control != inferred:
        previous = game.time_control
        game.time_control = inferred
        game.save(update_fields=["time_control", "updated_at"])
        logger.info(
            "Synced time_control for game=%s from %s to %s",
            game.pk,
            previous,
            inferred,
        )

    return inferred


def fetch_analysis_pgn(lichess_id: str) -> str:
    """Fetch a private analysis copy with clock comments enabled."""
    url = (
        f"https://lichess.org/game/export/{lichess_id}"
        "?clocks=true&evals=false&literate=false&opening=true"
    )
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/x-chess-pgn, text/plain, */*",
        },
        method="GET",
    )

    try:
        with urllib.request.urlopen(
            request,
            timeout=ANALYSIS_PGN_TIMEOUT_SECONDS,
        ) as response:
            chunks = []
            total = 0
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break

                total += len(chunk)
                if total > ANALYSIS_PGN_MAX_BYTES:
                    raise ChessRiskAnalysisError("Lichess PGN is too large")

                chunks.append(chunk)
    except (
        urllib.error.URLError,
        urllib.error.HTTPError,
        TimeoutError,
    ) as exc:
        raise ChessRiskAnalysisError(
            f"Could not fetch analysis PGN: {exc}",
        ) from exc

    try:
        text = b"".join(chunks).decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ChessRiskAnalysisError("Lichess PGN is not UTF-8") from exc

    if "[White" not in text or "[Black" not in text:
        raise ChessRiskAnalysisError("Lichess response is not a PGN")

    return text


def _require_file(path: Path, label: str) -> None:
    if not path.exists() or not path.is_file():
        raise ChessRiskAnalysisError(f"{label} not found: {path}")


def _validate_runtime_assets(model_dir: Path) -> None:
    _require_file(model_dir / "horizon_1" / "catboost.cbm", "H1 model")
    _require_file(model_dir / "horizon_3" / "catboost.cbm", "H3 model")


def run_runtime_analysis(game, *, pgn: str) -> dict:
    runtime_script = chess.risk_config.runtime_script_path()
    model_dir = chess.risk_config.model_dir()
    stockfish = chess.risk_config.stockfish_path()

    _require_file(runtime_script, "Risk runtime")
    _require_file(stockfish, "Stockfish")
    _validate_runtime_assets(model_dir)

    command = [
        chess.risk_config.runtime_python(),
        str(runtime_script),
        "--model-dir",
        str(model_dir),
        "--stockfish",
        str(stockfish),
        "--username",
        (getattr(settings, "LICHESS_USERNAME", "serge2k7") or "serge2k7"),
        "--fallback-time-control",
        game.time_control,
        "--movetime-ms",
        str(chess.risk_config.STOCKFISH_MOVETIME_MS),
        "--threshold-cp",
        str(chess.risk_config.SERIOUS_MISTAKE_THRESHOLD_CP),
    ]

    env = os.environ.copy()
    # Django app is ``chess``; isolated runtime must import python-chess.
    # Never leak /app via PYTHONPATH.
    env.pop("PYTHONPATH", None)

    try:
        completed = subprocess.run(
            command,
            input=pgn,
            text=True,
            capture_output=True,
            timeout=chess.risk_config.runtime_timeout_seconds(),
            cwd=str(runtime_script.parent),
            env=env,
            check=False,
        )
    except subprocess.TimeoutExpired as exc:
        raise ChessRiskAnalysisError("Risk analysis timed out") from exc
    except OSError as exc:
        raise ChessRiskAnalysisError(
            f"Could not start risk runtime: {exc}",
        ) from exc

    if completed.returncode != 0:
        detail = (
            completed.stderr or completed.stdout or "runtime failed"
        ).strip()
        detail = detail[-2000:]
        raise ChessRiskAnalysisError(detail)

    try:
        payload = json.loads(completed.stdout)
    except json.JSONDecodeError as exc:
        logger.error(
            "Risk runtime emitted invalid JSON: %r",
            completed.stdout[-1000:],
        )
        raise ChessRiskAnalysisError(
            "Risk runtime emitted invalid JSON",
        ) from exc

    if not isinstance(payload, dict) or not isinstance(
        payload.get("moves"),
        list,
    ):
        raise ChessRiskAnalysisError(
            "Risk runtime returned an invalid payload",
        )

    return payload

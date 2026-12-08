__all__ = [
    "MODEL_VERSION",
    "SERIOUS_MISTAKE_THRESHOLD_CP",
    "STOCKFISH_MOVETIME_MS",
    "analysis_enabled",
    "model_dir",
    "runtime_python",
    "runtime_script_path",
    "runtime_timeout_seconds",
    "stockfish_path",
]

import os
from pathlib import Path
import shutil
import sys

from django.conf import settings

MODEL_VERSION = "v3"
SERIOUS_MISTAKE_THRESHOLD_CP = 200
STOCKFISH_MOVETIME_MS = 100


def _env_bool(name: str, default: bool = False) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default

    return raw.strip().lower() in {"1", "true", "yes", "on", "y", "t"}


def analysis_enabled() -> bool:
    if getattr(settings, "RUNNING_TESTS", False):
        return False

    return _env_bool("CHESS_RISK_ANALYSIS_ENABLED", False)


def _repo_root() -> Path:
    # Local checkout: BASE_DIR=<repo>/notes. Docker: BASE_DIR=/app.
    return Path(settings.BASE_DIR).resolve().parent


def runtime_script_path() -> Path:
    configured = (os.environ.get("CHESS_RISK_RUNTIME_SCRIPT") or "").strip()
    if configured:
        return Path(configured)

    local = _repo_root() / "ml" / "runtime" / "analyze_game.py"
    if local.exists():
        return local

    return Path("/opt/chess-risk-runtime/analyze_game.py")


def model_dir() -> Path:
    configured = (os.environ.get("CHESS_RISK_MODEL_DIR") or "").strip()
    if configured:
        return Path(configured)

    local_artifacts = _repo_root() / "ml" / "artifacts" / "mistake_risk_v3"
    if local_artifacts.exists():
        return local_artifacts

    local_deploy = _repo_root() / "ml" / "deploy" / "v3"
    if local_deploy.exists():
        return local_deploy

    return Path("/opt/chess-risk-models/v3")


def stockfish_path() -> Path:
    configured = (os.environ.get("CHESS_RISK_STOCKFISH_PATH") or "").strip()
    if configured:
        return Path(configured)

    local_windows = _repo_root() / "tools" / "stockfish" / "stockfish.exe"
    if local_windows.exists():
        return local_windows

    discovered = shutil.which("stockfish")
    if discovered:
        return Path(discovered)

    return Path("/usr/games/stockfish")


def runtime_python() -> str:
    return (
        os.environ.get("CHESS_RISK_RUNTIME_PYTHON") or sys.executable
    ).strip()


def runtime_timeout_seconds() -> int:
    raw = (
        os.environ.get("CHESS_RISK_RUNTIME_TIMEOUT_SECONDS") or "180"
    ).strip()
    try:
        return max(30, min(int(raw), 900))
    except ValueError:
        return 180

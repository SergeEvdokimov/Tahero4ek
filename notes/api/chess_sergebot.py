__all__ = [
    "SergeBotConfigView",
    "SergeBotMoveRateThrottle",
    "SergeBotMoveView",
]

import re

from rest_framework import status
from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView

import chess.sergebot_config
import chess.sergebot_service

MAX_FEN_LENGTH = 120
UCI_RE = re.compile(r"^[a-h][1-8][a-h][1-8][qrbn]?$")


class SergeBotMoveRateThrottle(AnonRateThrottle):
    scope = "sergebot_move"


def _fen_side_to_move(fen: str) -> str | None:
    """Parse side-to-move from FEN without importing python-chess.

    Django's app package is also named ``chess``, so python-chess cannot be
    imported inside the web process.
    """
    parts = fen.split()
    if len(parts) < 2:
        return None

    if parts[1] == "w":
        return "white"

    if parts[1] == "b":
        return "black"

    return None


def _looks_like_fen(fen: str) -> bool:
    parts = fen.split()
    if len(parts) < 4 or len(parts) > 6:
        return False

    placement, turn, castling, ep = parts[:4]
    if turn not in {"w", "b"}:
        return False

    if not re.fullmatch(r"[rnbqkpRNBQKP1-8/]+", placement):
        return False

    if "/" not in placement or placement.count("/") != 7:
        return False

    if castling != "-" and not re.fullmatch(r"[KQkq]+", castling):
        return False

    if ep != "-" and not re.fullmatch(r"[a-h][36]", ep):
        return False

    return True


class SergeBotConfigView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request):
        return Response(
            {
                "enabled": chess.sergebot_config.enabled(),
                "modes": [
                    {
                        "id": mode_id,
                        "label": chess.sergebot_config.MODE_LABELS[mode_id],
                    }
                    for mode_id in chess.sergebot_config.MODES
                ],
                "default_mode": chess.sergebot_config.DEFAULT_MODE,
                "time_controls": [
                    {
                        "id": tc_id,
                        "label": chess.sergebot_config.TIME_CONTROL_LABELS[
                            tc_id
                        ],
                    }
                    for tc_id in chess.sergebot_config.TIME_CONTROL_ORDER
                ],
                "default_time_control": (
                    chess.sergebot_config.DEFAULT_TIME_CONTROL
                ),
            },
        )


class SergeBotMoveView(APIView):
    authentication_classes = []
    permission_classes = []
    throttle_classes = [SergeBotMoveRateThrottle]

    def post(self, request):
        if not chess.sergebot_config.enabled():
            return Response(
                {
                    "detail": "SergeBot is disabled.",
                    "enabled": False,
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        if not isinstance(request.data, dict):
            return Response(
                {"detail": "JSON object required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        fen = str(request.data.get("fen") or "").strip()
        if not fen or len(fen) > MAX_FEN_LENGTH or not _looks_like_fen(fen):
            return Response(
                {"detail": "Invalid FEN."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        mode = str(request.data.get("mode") or "").strip().lower()
        if mode not in chess.sergebot_config.MODES:
            return Response(
                {"detail": "Invalid mode."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        bot_color = str(request.data.get("bot_color") or "").strip().lower()
        if bot_color not in {"white", "black"}:
            return Response(
                {"detail": "Invalid bot_color."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        time_control = (
            str(request.data.get("time_control") or "rapid").strip().lower()
        )
        if time_control not in chess.sergebot_config.TIME_CONTROLS:
            return Response(
                {"detail": "Invalid time_control."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        side = _fen_side_to_move(fen)
        if side is None:
            return Response(
                {"detail": "Invalid FEN."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if side != bot_color:
            return Response(
                {"detail": "FEN side to move must match bot_color."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = chess.sergebot_service.request_move(
                fen=fen,
                mode=mode,
                bot_color=bot_color,
                time_control=time_control,
            )
        except chess.sergebot_service.SergeBotClientError as exc:
            return Response(
                {"detail": str(exc)},
                status=exc.status_code,
            )

        move_uci = str(payload.get("move") or "").strip().lower()
        if not UCI_RE.fullmatch(move_uci):
            return Response(
                {"detail": "SergeBot returned an invalid move."},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        san = str(payload.get("san") or "").strip()
        source = payload.get("source") or chess.sergebot_config.SOURCE_VERSION
        return Response(
            {
                "move": move_uci,
                "san": san,
                "mode": mode,
                "thinking_ms": int(payload.get("thinking_ms") or 0),
                "source": str(source),
                "opening_prior_used": bool(payload.get("opening_prior_used")),
                "opening_samples": payload.get("opening_samples"),
            },
        )

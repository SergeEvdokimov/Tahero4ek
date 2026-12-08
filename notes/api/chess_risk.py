__all__ = ["ChessGameRiskView", "serialize_risk_analysis"]

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

import chess.models
import chess.risk_models
import chess.risk_service


def serialize_risk_analysis(game) -> dict:
    supported = chess.risk_service.is_supported_game(game)
    try:
        analysis = game.risk_analysis
    except chess.risk_models.ChessRiskAnalysis.DoesNotExist:
        analysis = None

    if analysis is None:
        return {
            "supported": supported,
            "status": "none",
            "model_version": None,
            "threshold_cp": 200,
            "summary": None,
            "moves": [],
            "updated_at": None,
        }

    payload = analysis.payload if isinstance(analysis.payload, dict) else {}
    moves = (
        payload.get("moves") if isinstance(payload.get("moves"), list) else []
    )
    summary = (
        payload.get("summary")
        if isinstance(payload.get("summary"), dict)
        else None
    )
    if analysis.status != chess.risk_models.ChessRiskAnalysis.Status.DONE:
        moves = []
        summary = None

    return {
        "supported": supported,
        "status": analysis.status,
        "model_version": analysis.model_version,
        "threshold_cp": analysis.threshold_cp,
        "summary": summary,
        "moves": moves,
        "updated_at": (
            analysis.updated_at.isoformat() if analysis.updated_at else None
        ),
    }


class ChessGameRiskView(APIView):
    authentication_classes = []
    permission_classes = []

    def get(self, request, slug):
        try:
            game = chess.models.SpecialGame.objects.get(
                slug=slug,
                ready_to_publish=True,
            )
        except chess.models.SpecialGame.DoesNotExist:
            return Response(
                {"detail": "Not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        return Response(serialize_risk_analysis(game))

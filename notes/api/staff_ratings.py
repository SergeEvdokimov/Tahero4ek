from __future__ import annotations

__all__ = [
    "StaffRatingSyncThrottle",
    "StaffLichessRatingSyncView",
]

import logging

from rest_framework.authentication import SessionAuthentication
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle
from rest_framework.views import APIView

from api.auth import IsVerifiedStaff
import chess.lichess_ratings

logger = logging.getLogger(__name__)


class StaffRatingSyncThrottle(UserRateThrottle):
    scope = "staff_rating_sync"


class StaffLichessRatingSyncView(APIView):
    authentication_classes = [SessionAuthentication]
    permission_classes = [IsVerifiedStaff]
    throttle_classes = [StaffRatingSyncThrottle]

    def post(self, request):
        try:
            result = chess.lichess_ratings.sync_lichess_ratings()
        except chess.lichess_ratings.LichessRatingSyncError as exc:
            logger.warning(
                "Lichess rating sync failed user=%s: %s",
                getattr(request.user, "username", "?"),
                exc.message,
            )
            return Response({"detail": exc.message}, status=exc.status_code)

        payload = result.as_dict()
        payload["ok"] = True
        payload["message"] = "Рейтинги Lichess обновлены."
        return Response(payload)

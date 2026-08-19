__all__ = ["HealthRateThrottle", "HealthView"]

from rest_framework.response import Response
from rest_framework.throttling import AnonRateThrottle
from rest_framework.views import APIView


class HealthRateThrottle(AnonRateThrottle):
    """Public liveness probe — keep cheaper than general anon traffic."""

    scope = "health"


class HealthView(APIView):
    """Liveness probe for the DRF layer and the Next.js client."""

    authentication_classes = []
    permission_classes = []
    throttle_classes = [HealthRateThrottle]

    def get(self, request):
        return Response({"status": "ok"})

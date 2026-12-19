from __future__ import annotations

from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.renderers import JSONRenderer
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.health.serializers import LivenessSerializer, ReadinessSerializer
from apps.health.services import readiness

SERVICE_NAME = "resumeintel-backend"
SERVICE_VERSION = "0.1.0"


class LivenessView(APIView):
    """Process liveness. Never touches dependencies, so it stays cheap and always answers."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes: list = []
    renderer_classes = [JSONRenderer]  # probes return plain JSON, not the API envelope

    @extend_schema(responses={200: LivenessSerializer}, tags=["health"])
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return Response(
            {"status": "ok", "service": SERVICE_NAME, "version": SERVICE_VERSION},
            status=status.HTTP_200_OK,
        )


class ReadinessView(APIView):
    """Dependency readiness. Returns 503 when PostgreSQL is down so load balancers stop routing."""

    permission_classes = [AllowAny]
    authentication_classes: list = []
    throttle_classes: list = []
    renderer_classes = [JSONRenderer]  # probes return plain JSON, not the API envelope

    @extend_schema(responses={200: ReadinessSerializer, 503: ReadinessSerializer}, tags=["health"])
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        payload = readiness()
        http_status = (
            status.HTTP_503_SERVICE_UNAVAILABLE
            if payload["status"] == "down"
            else status.HTTP_200_OK
        )
        return Response(payload, status=http_status)

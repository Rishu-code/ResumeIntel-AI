"""Score trend endpoint (FR-601). Owner-only; reads stored analyses."""

from __future__ import annotations

from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.analysis.resume_views import _owned_resume
from apps.analysis.trend import TREND_LIMIT, version_trend


class ResumeTrendView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: OpenApiTypes.OBJECT})
    def get(self, request: Request, pk: str) -> Response:
        """Scores for the last 10 versions, oldest first. Unanalysed versions have overall null."""
        resume = _owned_resume(request, pk)
        points = version_trend(resume, limit=TREND_LIMIT)
        return Response(
            {
                "resume_id": str(resume.pk),
                "limit": TREND_LIMIT,
                "points": points,
                "disclaimer": (
                    "Scores are estimates produced by ResumeIntel AI from fixed rules. "
                    "They are not results from an employer's applicant tracking system."
                ),
            }
        )

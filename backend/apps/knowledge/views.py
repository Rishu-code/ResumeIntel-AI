"""Knowledge base API (FR-802). Read-only for signed-in users; ingest and approval stay in admin.

Only approved sources are listed or searched. Each search hit carries its source ID and licence,
so any suggestion grounded on it can cite where it came from.
"""

from __future__ import annotations

from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import generics
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.knowledge.models import KnowledgeSource
from apps.knowledge.serializers import (
    KnowledgeHitSerializer,
    KnowledgeSearchQuerySerializer,
    KnowledgeSourceSerializer,
)
from apps.knowledge.services import retrieve


class KnowledgeSourceListView(generics.ListAPIView):
    """Approved knowledge sources, with the licence each one was ingested under."""

    serializer_class = KnowledgeSourceSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):  # type: ignore[no-untyped-def]
        return KnowledgeSource.objects.filter(status=KnowledgeSource.Status.APPROVED).order_by(
            "slug"
        )


class KnowledgeSearchView(APIView):
    """Keyword search over approved chunks. Returns no hits for a query with no usable terms."""

    permission_classes = [IsAuthenticated]

    @extend_schema(
        parameters=[
            OpenApiParameter("q", str, required=True, description="Search text, up to 300 chars."),
            OpenApiParameter("limit", int, required=False, description="1 to 10, default 3."),
        ],
        responses={200: KnowledgeHitSerializer(many=True)},
    )
    def get(self, request: Request) -> Response:
        query = KnowledgeSearchQuerySerializer(data=request.query_params)
        query.is_valid(raise_exception=True)
        hits = retrieve(query.validated_data["q"], limit=query.validated_data["limit"])
        return Response(KnowledgeHitSerializer(hits, many=True).data)

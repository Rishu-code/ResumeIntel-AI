from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import QuerySet
from django.http import HttpResponse
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.cover_letters.drafting import VARIANTS, draft_letter
from apps.cover_letters.errors import CoverLetterError
from apps.cover_letters.export import FORMATS, file_name, render_docx, render_pdf
from apps.cover_letters.models import CoverLetter
from apps.cover_letters.serializers import CoverLetterSerializer
from core.audit import record
from core.viewsets import OwnedModelViewSet


class CoverLetterDraftSerializer(serializers.Serializer):
    tone = serializers.ChoiceField(choices=CoverLetter.Tone.choices, required=False)
    variant = serializers.IntegerField(min_value=0, max_value=VARIANTS - 1, required=False)
    company_info = serializers.CharField(max_length=2000, required=False, allow_blank=True)


class CoverLetterViewSet(OwnedModelViewSet):
    """Drafts, final letters and exports. The body is never written to the audit log."""

    serializer_class = CoverLetterSerializer
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "cover_letter"
    search_fields = ["title"]
    filterset_fields = ["status", "tone", "job"]
    ordering_fields = ["updated_at", "created_at", "title"]

    def get_queryset(self) -> QuerySet[CoverLetter]:
        base = CoverLetter.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    @transaction.atomic
    def perform_create(self, serializer: Any) -> None:
        letter = serializer.save(owner=self.request.user)
        record("cover_letter.created", actor=self.request.user, obj=letter)

    @extend_schema(request=CoverLetterDraftSerializer, responses={200: OpenApiTypes.OBJECT})
    @action(detail=True, methods=["post"])
    def draft(self, request: Request, pk: str | None = None) -> Response:
        """Writes the body from the linked job, resume and company details.

        Each call without a variant moves to the next wording. The facts do not change.
        """
        body = CoverLetterDraftSerializer(data=request.data or {})
        body.is_valid(raise_exception=True)
        data = body.validated_data
        result = draft_letter(
            self.get_object(),
            actor=request.user,
            tone=data.get("tone"),
            variant=data.get("variant"),
            company_info=data.get("company_info"),
        )
        return Response(
            {
                "body": result.body,
                "tone": result.tone,
                "variant": result.variant,
                "claims": result.claims,
                "achievements": result.achievements,
                "notes": result.notes,
            }
        )

    @extend_schema(
        parameters=[
            OpenApiParameter("output", str, enum=sorted(FORMATS), description="pdf or docx"),
        ],
        responses={(200, mime): OpenApiTypes.BINARY for mime in FORMATS.values()},
    )
    @action(detail=True, methods=["get"])
    def export(self, request: Request, pk: str | None = None) -> HttpResponse:
        """Downloads the letter as a PDF or DOCX file. The text is exported as it is."""
        letter = self.get_object()
        fmt = str(request.query_params.get("output", "pdf")).lower()
        if fmt not in FORMATS:
            raise CoverLetterError("invalid_format", 400, "Choose the format pdf or docx.")
        if not letter.body.strip():
            raise CoverLetterError(
                "nothing_to_export", 400, "Draft the letter before exporting it."
            )
        if fmt == "pdf":
            content = render_pdf(letter.title, letter.body)
        else:
            content = render_docx(letter.title, letter.body)
        record("cover_letter.exported", actor=request.user, obj=letter, metadata={"format": fmt})
        response = HttpResponse(content, content_type=FORMATS[fmt])
        response["Content-Disposition"] = f'attachment; filename="{file_name(letter.title, fmt)}"'
        return response

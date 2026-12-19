from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework import status
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response

from apps.resumes.api_errors import ResumeApiError
from apps.resumes.models import (
    Resume,
    ResumeParseJob,
    ResumeParseResult,
    ResumeSection,
    ResumeVersion,
)
from apps.resumes.parsing.errors import ResumeParseError
from apps.resumes.serializers import (
    ResumeParseJobSerializer,
    ResumeSectionReadSerializer,
    ResumeSerializer,
    ResumeUploadInputSerializer,
    ResumeVersionSerializer,
    ResumeVersionSummarySerializer,
)
from apps.resumes.services import create_resume, create_resume_version, soft_delete_resume
from apps.resumes.throttles import ResumeUploadThrottle
from apps.resumes.uploads import accept_upload, check_content_length, request_parse
from core.viewsets import (
    OwnedCreateListViewSet,
    OwnedModelViewSet,
    OwnedReadOnlyViewSet,
)


class ResumeViewSet(OwnedModelViewSet):
    """Resumes the caller owns. DELETE removes the original file; versions stay until purged."""

    serializer_class = ResumeSerializer
    search_fields = ["title"]
    ordering_fields = ["created_at", "updated_at", "title"]
    filterset_fields = ["language"]

    def get_queryset(self) -> QuerySet[Resume]:
        if getattr(self, "swagger_fake_view", False):
            return Resume.objects.none()
        user = self.request.user
        if not user.is_authenticated:
            return Resume.objects.none()
        return Resume.objects.filter(owner=user)  # `objects` already excludes soft-deleted rows

    def perform_create(self, serializer: Any) -> None:
        resume = create_resume(
            owner=self.request.user,
            title=serializer.validated_data["title"],
            language=serializer.validated_data.get("language", "en"),
        )
        serializer.instance = resume

    def perform_update(self, serializer: Any) -> None:
        serializer.save()

    def perform_destroy(self, instance: Resume) -> None:
        soft_delete_resume(instance, actor=self.request.user)

    @extend_schema(responses={204: None})
    def destroy(self, request: Any, *args: Any, **kwargs: Any) -> Response:
        self.perform_destroy(self.get_object())
        return Response(status=status.HTTP_204_NO_CONTENT)

    @extend_schema(
        request=ResumeUploadInputSerializer,
        responses={202: OpenApiTypes.OBJECT},
    )
    @action(
        detail=False,
        methods=["post"],
        url_path="upload",
        parser_classes=[MultiPartParser, FormParser],
        throttle_classes=[ResumeUploadThrottle],
    )
    def upload(self, request: Request) -> Response:
        """Upload a PDF, DOCX or TXT resume. Parsing runs in the background; poll the job."""
        check_content_length(request.META.get("CONTENT_LENGTH"))
        serializer = ResumeUploadInputSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        resume, job = accept_upload(
            owner=request.user,
            uploaded=serializer.validated_data["file"],
            title=serializer.validated_data.get("title") or None,
        )
        return Response(
            {
                "resume": ResumeSerializer(resume, context=self.get_serializer_context()).data,
                "job": ResumeParseJobSerializer(job).data,
            },
            status=status.HTTP_202_ACCEPTED,
        )

    @extend_schema(request=None, responses={202: OpenApiTypes.OBJECT})
    @action(detail=True, methods=["post"], throttle_classes=[ResumeUploadThrottle])
    def parse(self, request: Request, pk: str | None = None) -> Response:
        """Queue a new parse of the stored original file."""
        resume = self.get_object()
        try:
            job = request_parse(resume=resume, actor=request.user)
        except ResumeParseError as exc:
            raise ResumeApiError(exc.code, exc.message) from exc
        return Response(ResumeParseJobSerializer(job).data, status=status.HTTP_202_ACCEPTED)

    @extend_schema(
        parameters=[
            OpenApiParameter("version", OpenApiTypes.UUID, required=False),
        ],
        responses={200: OpenApiTypes.OBJECT},
    )
    @action(detail=True, methods=["get"])
    def preview(self, request: Request, pk: str | None = None) -> Response:
        """Parsed fields, sections, warnings and page text with positions for one version."""
        resume = self.get_object()
        versions = ResumeVersion.objects.filter(resume=resume, parse_result__isnull=False)
        version_id = request.query_params.get("version")
        if version_id:
            versions = versions.filter(pk=version_id)
        version = versions.select_related("parse_result").order_by("-version_number").first()
        if version is None:
            raise ResumeApiError("not_parsed")
        result: ResumeParseResult = version.parse_result
        return Response(
            {
                "resume": str(resume.pk),
                "version": str(version.pk),
                "version_number": version.version_number,
                "overall_confidence": result.overall_confidence,
                "parsed": result.data,
                "pages": result.pages,
            }
        )

    @extend_schema(responses=ResumeVersionSummarySerializer(many=True))
    @action(detail=True, methods=["get"])
    def versions(self, request: Request, pk: str | None = None) -> Response:
        """Version history for this resume, newest first."""
        resume = self.get_object()
        queryset = ResumeVersion.objects.filter(resume=resume).select_related("parse_result")
        page = self.paginate_queryset(queryset.order_by("-version_number"))
        serializer = ResumeVersionSummarySerializer(
            page if page is not None else queryset, many=True
        )
        if page is not None:
            return self.get_paginated_response(serializer.data)
        return Response(serializer.data)


class ResumeVersionViewSet(OwnedCreateListViewSet):
    """Versions are append-only: list, read and create. They cannot be edited or deleted."""

    serializer_class = ResumeVersionSerializer
    owner_lookup = "resume__owner"
    filterset_fields = ["resume", "source"]
    ordering_fields = ["created_at", "version_number"]
    ordering = ["-version_number"]

    def get_queryset(self) -> QuerySet[ResumeVersion]:
        base = ResumeVersion.objects.select_related("resume").filter(
            resume__deleted_at__isnull=True
        )
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(resume__owner=user)

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        version = create_resume_version(
            resume=data["resume"],
            actor=self.request.user,
            source=data["source"],
            content_text=data["content_text"],
            sections=[dict(section) for section in data.get("sections_input", [])],
        )
        serializer.instance = version


class ResumeSectionViewSet(OwnedReadOnlyViewSet):
    """Sections of the caller's own resume versions."""

    serializer_class = ResumeSectionReadSerializer
    owner_lookup = "version__resume__owner"
    filterset_fields = ["version", "kind"]
    ordering = ["position"]
    ordering_fields = ["position"]

    def get_queryset(self) -> QuerySet[ResumeSection]:
        base = ResumeSection.objects.select_related("version__resume").filter(
            version__resume__deleted_at__isnull=True
        )
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(version__resume__owner=user)


class ResumeParseJobViewSet(OwnedReadOnlyViewSet):
    """Status and progress of parse jobs. Poll GET /resume-parse-jobs/{id}/ until finished."""

    serializer_class = ResumeParseJobSerializer
    owner_lookup = "owner"
    filterset_fields = ["resume", "status"]
    ordering = ["-created_at"]
    ordering_fields = ["created_at", "finished_at"]
    queryset = ResumeParseJob.objects.filter(resume__deleted_at__isnull=True)

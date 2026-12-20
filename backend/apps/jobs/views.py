from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle
from rest_framework.views import APIView

from apps.jobs.models import JobDescription, JobMatch, SkillGap
from apps.jobs.serializers import (
    JobCompareRequestSerializer,
    JobDescriptionSerializer,
    JobMatchSerializer,
    SkillGapSerializer,
)
from apps.jobs.services import compare_jobs, create_job_description, run_job_match
from core.viewsets import OwnedCreateListViewSet, OwnedModelViewSet, OwnedReadOnlyViewSet


class JobDescriptionViewSet(OwnedModelViewSet):
    """Job descriptions the caller saved. Requirements are set on create and then read-only."""

    serializer_class = JobDescriptionSerializer
    search_fields = ["title", "company"]
    ordering_fields = ["created_at", "title", "company"]
    filterset_fields = ["company"]

    def get_queryset(self) -> QuerySet[JobDescription]:
        base = JobDescription.objects.prefetch_related("requirements__skill")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        requirements = data.pop("requirements_input", [])
        serializer.instance = create_job_description(
            owner=self.request.user,
            data=dict(data),
            requirements=[dict(r) for r in requirements],
        )

    def perform_update(self, serializer: Any) -> None:
        serializer.validated_data.pop("requirements_input", None)
        serializer.save()


class JobMatchViewSet(OwnedCreateListViewSet):
    """Queued matches between one job and one resume version. Scores come from the pipeline."""

    serializer_class = JobMatchSerializer
    filterset_fields = ["status", "job", "resume_version"]
    ordering_fields = ["created_at", "score"]

    def get_queryset(self) -> QuerySet[JobMatch]:
        base = JobMatch.objects.select_related("job", "resume_version")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        serializer.instance = run_job_match(
            owner=self.request.user,
            job=data["job"],
            resume_version=data["resume_version"],
        )


class JobCompareView(APIView):
    """Scores several saved jobs against one resume version and ranks them, best first."""

    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"

    @extend_schema(request=JobCompareRequestSerializer, responses={201: OpenApiTypes.OBJECT})
    def post(self, request: Request) -> Response:
        serializer = JobCompareRequestSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        ids = serializer.validated_data["job_ids"]
        jobs = list(JobDescription.objects.filter(owner=request.user, pk__in=ids))
        if len(jobs) != len(ids):
            raise ValidationError({"job_ids": ["One or more jobs were not found."]})
        by_id = {job.pk: job for job in jobs}
        ordered = [by_id[pk] for pk in ids]
        rows = compare_jobs(
            owner=request.user,
            jobs=ordered,
            resume_version=serializer.validated_data["resume_version"],
        )
        return Response({"rows": rows, "count": len(rows)}, status=status.HTTP_201_CREATED)


class SkillGapViewSet(OwnedReadOnlyViewSet):
    serializer_class = SkillGapSerializer
    filterset_fields = ["job_match", "importance", "status"]
    ordering = ["-importance", "skill__name"]
    ordering_fields = ["importance", "created_at"]

    def get_queryset(self) -> QuerySet[SkillGap]:
        base = SkillGap.objects.select_related("skill", "job_match")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

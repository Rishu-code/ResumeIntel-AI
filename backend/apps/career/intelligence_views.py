"""FR-602 improvement goals and FR-904 roadmap generation. Every lookup is scoped to the caller."""

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django.shortcuts import get_object_or_404
from drf_spectacular.utils import extend_schema
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.career.improvement import progress, record_cycle
from apps.career.models import CareerRoadmap, ImprovementGoal
from apps.career.roadmap import generate_steps
from apps.jobs.models import JobDescription, JobMatch
from apps.resumes.models import Resume, ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField
from core.viewsets import OwnedModelViewSet


def _resumes(user: Any) -> QuerySet[Resume]:
    return Resume.objects.filter(owner=user)


def _versions(user: Any) -> QuerySet[ResumeVersion]:
    return ResumeVersion.objects.filter(resume__owner=user)


def _jobs(user: Any) -> QuerySet[JobDescription]:
    return JobDescription.objects.filter(owner=user)


def _matches(user: Any) -> QuerySet[JobMatch]:
    return JobMatch.objects.filter(owner=user)


class ImprovementGoalSerializer(serializers.ModelSerializer):
    resume = OwnedPrimaryKeyRelatedField(model=Resume, scope=_resumes)
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs, allow_null=True, required=False
    )
    target_score = serializers.IntegerField(
        min_value=0, max_value=100, allow_null=True, required=False
    )

    class Meta:
        model = ImprovementGoal
        fields = ["id", "resume", "target_role", "target_score", "job", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ImprovementGoalViewSet(OwnedModelViewSet):
    serializer_class = ImprovementGoalSerializer
    filterset_fields = ["resume"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[ImprovementGoal]:
        base = ImprovementGoal.objects.select_related("resume", "job")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)


def _goal_for(request: Request, pk: str) -> ImprovementGoal:
    return get_object_or_404(
        ImprovementGoal.objects.select_related("resume", "job"), pk=pk, owner=request.user
    )


class CycleInputSerializer(serializers.Serializer):
    resume_version = OwnedPrimaryKeyRelatedField(model=ResumeVersion, scope=_versions)


class GoalCycleView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=CycleInputSerializer, responses={201: None}, tags=["career"])
    def post(self, request: Request, pk: str) -> Response:
        goal = _goal_for(request, pk)
        serializer = CycleInputSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        cycle = record_cycle(goal, serializer.validated_data["resume_version"])
        return Response(
            {
                "position": cycle.position,
                "version_id": str(cycle.resume_version_id),
                "overall_score": cycle.overall_score,
                "match_score": cycle.match_score,
                "category_scores": cycle.category_scores,
            },
            status=201,
        )


class GoalProgressView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(responses={200: None}, tags=["career"])
    def get(self, request: Request, pk: str) -> Response:
        return Response(progress(_goal_for(request, pk)))


class RoadmapGenerateInputSerializer(serializers.Serializer):
    job_match = OwnedPrimaryKeyRelatedField(model=JobMatch, scope=_matches)


class RoadmapGenerateView(APIView):
    permission_classes = [IsAuthenticated]

    @extend_schema(request=RoadmapGenerateInputSerializer, responses={200: None}, tags=["career"])
    def post(self, request: Request, pk: str) -> Response:
        roadmap = get_object_or_404(CareerRoadmap, pk=pk, owner=request.user)
        serializer = RoadmapGenerateInputSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        match = serializer.validated_data["job_match"]
        result = generate_steps(roadmap, match.result or {})
        return Response({"roadmap_id": str(roadmap.pk), "job_match_id": str(match.pk), **result})

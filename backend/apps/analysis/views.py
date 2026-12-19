from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.analysis.models import AgentExecution, ResumeAnalysis, ResumeRecommendation
from apps.analysis.serializers import (
    AgentExecutionSerializer,
    ResumeAnalysisSerializer,
    ResumeRecommendationSerializer,
)
from apps.analysis.services import queue_analysis
from core.viewsets import OwnedCreateListViewSet, OwnedModelViewSet, OwnedReadOnlyViewSet


class ResumeAnalysisViewSet(OwnedCreateListViewSet):
    """Create (queues work), list and retrieve analyses. Results are read-only."""

    serializer_class = ResumeAnalysisSerializer
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "analysis"
    filterset_fields = ["status", "resume_version", "target_job"]
    ordering_fields = ["created_at", "completed_at"]

    def get_queryset(self) -> QuerySet[ResumeAnalysis]:
        base = ResumeAnalysis.objects.select_related("score").prefetch_related(
            "issues", "recommendations"
        )
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        data = serializer.validated_data
        serializer.instance = queue_analysis(
            owner=self.request.user,
            resume_version=data["resume_version"],
            target_job=data.get("target_job"),
        )


class ResumeRecommendationViewSet(OwnedModelViewSet):
    """Recommendations can be accepted or rejected. Other fields are generated, not edited."""

    serializer_class = ResumeRecommendationSerializer
    owner_lookup = "analysis__owner"
    http_method_names = ["get", "patch", "head", "options"]
    filterset_fields = ["status", "analysis", "priority"]
    ordering = ["priority", "-created_at"]
    ordering_fields = ["priority", "created_at"]

    def get_queryset(self) -> QuerySet[ResumeRecommendation]:
        base = ResumeRecommendation.objects.select_related("analysis")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(analysis__owner=user)


class AgentExecutionViewSet(OwnedReadOnlyViewSet):
    """Operational record of agent runs for the caller. Contains no prompt or resume text."""

    serializer_class = AgentExecutionSerializer
    filterset_fields = ["status", "agent_name"]
    ordering_fields = ["created_at", "finished_at"]

    def get_queryset(self) -> QuerySet[AgentExecution]:
        base = AgentExecution.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.db.models import QuerySet
from rest_framework.exceptions import PermissionDenied
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.github_analysis.models import GitHubAnalysis
from apps.github_analysis.serializers import GitHubAnalysisSerializer
from apps.github_analysis.services import create_github_analysis
from core.viewsets import OwnedCreateListViewSet


class GitHubAnalysisViewSet(OwnedCreateListViewSet):
    """Gated by settings.FEATURE_GITHUB_ANALYSIS. Reads stay available so history is visible."""

    serializer_class = GitHubAnalysisSerializer
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "github"
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[GitHubAnalysis]:
        base = GitHubAnalysis.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        if not settings.FEATURE_GITHUB_ANALYSIS:
            raise PermissionDenied("GitHub analysis is not available yet.")
        data = serializer.validated_data
        serializer.instance = create_github_analysis(
            owner=self.request.user,
            username=data["username"],
            resume_version=data.get("resume_version"),
            job=data.get("job"),
        )

from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.portfolio.models import PortfolioAnalysis
from apps.portfolio.serializers import PortfolioAnalysisSerializer
from apps.portfolio.services import create_portfolio_analysis
from core.viewsets import OwnedCreateListViewSet


class PortfolioAnalysisViewSet(OwnedCreateListViewSet):
    """Submit a portfolio address and read its checks. Each submission reads the page once."""

    serializer_class = PortfolioAnalysisSerializer
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "portfolio"
    filterset_fields = ["status"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[PortfolioAnalysis]:
        base = PortfolioAnalysis.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

    def perform_create(self, serializer: Any) -> None:
        serializer.instance = create_portfolio_analysis(
            owner=self.request.user,
            url=serializer.validated_data["url"],
        )

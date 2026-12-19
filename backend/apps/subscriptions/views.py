from __future__ import annotations

from django.db.models import QuerySet

from apps.subscriptions.models import Subscription, UsageRecord
from apps.subscriptions.serializers import SubscriptionSerializer, UsageRecordSerializer
from core.viewsets import OwnedReadOnlyViewSet


class SubscriptionViewSet(OwnedReadOnlyViewSet):
    """The caller's subscriptions. Created and changed by the billing integration, not the API."""

    serializer_class = SubscriptionSerializer
    filterset_fields = ["plan", "status"]
    ordering_fields = ["created_at", "current_period_end"]

    def get_queryset(self) -> QuerySet[Subscription]:
        base = Subscription.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)


class UsageRecordViewSet(OwnedReadOnlyViewSet):
    serializer_class = UsageRecordSerializer
    filterset_fields = ["feature", "period_start"]
    ordering = ["-period_start", "feature"]
    ordering_fields = ["period_start", "feature"]

    def get_queryset(self) -> QuerySet[UsageRecord]:
        base = UsageRecord.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

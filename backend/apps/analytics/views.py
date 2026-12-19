from __future__ import annotations

from django.db.models import QuerySet
from rest_framework import serializers
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.analytics.models import UserFeedback
from core.viewsets import OwnedCreateListViewSet


class UserFeedbackSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserFeedback
        fields = ["id", "category", "message", "page_path", "rating", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate_message(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Tell us what you think.")
        return value.strip()


class UserFeedbackViewSet(OwnedCreateListViewSet):
    """Users send feedback and can see what they sent. Staff read the rest in the admin."""

    serializer_class = UserFeedbackSerializer
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "feedback"
    filterset_fields = ["category"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[UserFeedback]:
        base = UserFeedback.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)

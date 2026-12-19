from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from django.utils import timezone
from rest_framework import serializers

from apps.notifications.models import Notification
from core.viewsets import OwnedModelViewSet


class ReadFlagField(serializers.BooleanField):
    """Reads as `read_at is not None` and writes by setting or clearing `read_at`."""

    def get_attribute(self, instance: Notification) -> bool:
        return instance.read_at is not None


class NotificationSerializer(serializers.ModelSerializer):
    is_read = ReadFlagField(required=False)

    class Meta:
        model = Notification
        fields = ["id", "kind", "title", "body", "is_read", "read_at", "created_at"]
        read_only_fields = ["id", "kind", "title", "body", "read_at", "created_at"]

    def update(self, instance: Notification, validated_data: dict[str, Any]) -> Notification:
        # The only change a client may make is marking a notification read (or unread).
        if "is_read" in validated_data:
            instance.read_at = timezone.now() if validated_data["is_read"] else None
            instance.save(update_fields=["read_at", "updated_at"])
        return instance


class NotificationViewSet(OwnedModelViewSet):
    """Notifications for the caller.

    Clients can list, read and mark them read; they can never create them.
    """

    serializer_class = NotificationSerializer
    http_method_names = ["get", "patch", "head", "options"]
    filterset_fields = ["kind"]
    ordering_fields = ["created_at"]

    def get_queryset(self) -> QuerySet[Notification]:
        base = Notification.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        queryset = base.filter(owner=user)
        if self.request.query_params.get("unread") == "true":
            queryset = queryset.filter(read_at__isnull=True)
        return queryset

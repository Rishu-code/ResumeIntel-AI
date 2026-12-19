from __future__ import annotations

from typing import Any

from django.db.models import QuerySet
from rest_framework.throttling import ScopedRateThrottle, UserRateThrottle

from apps.chatbot.models import ChatConversation, ChatMessage
from apps.chatbot.serializers import ChatConversationSerializer, ChatMessageSerializer
from apps.chatbot.services import post_user_message
from core.viewsets import OwnedCreateListViewSet, OwnedModelViewSet


class ChatConversationViewSet(OwnedModelViewSet):
    serializer_class = ChatConversationSerializer
    search_fields = ["title"]
    ordering_fields = ["updated_at", "created_at"]

    def get_queryset(self) -> QuerySet[ChatConversation]:
        base = ChatConversation.objects.all()
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(owner=user)


class ChatMessageViewSet(OwnedCreateListViewSet):
    """Posts user messages and lists history. Assistant replies are not generated yet."""

    serializer_class = ChatMessageSerializer
    owner_lookup = "conversation__owner"
    throttle_classes = [UserRateThrottle, ScopedRateThrottle]
    throttle_scope = "chat"
    filterset_fields = ["conversation"]
    ordering = ["position"]
    ordering_fields = ["position", "created_at"]

    def get_queryset(self) -> QuerySet[ChatMessage]:
        base = ChatMessage.objects.select_related("conversation")
        if getattr(self, "swagger_fake_view", False):
            return base.none()
        user = self.request.user
        if not user.is_authenticated:
            return base.none()
        return base.filter(conversation__owner=user)

    def perform_create(self, serializer: Any) -> None:
        serializer.instance = post_user_message(
            conversation=serializer.validated_data["conversation"],
            actor=self.request.user,
            content=serializer.validated_data["content"],
        )

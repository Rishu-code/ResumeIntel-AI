from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.chatbot.models import ChatConversation, ChatMessage
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


def _conversations_for(user: Any) -> Any:
    return ChatConversation.objects.filter(owner=user)


class ChatConversationSerializer(serializers.ModelSerializer):
    context_resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion, scope=_versions_for, required=False, allow_null=True
    )

    class Meta:
        model = ChatConversation
        fields = ["id", "title", "context_resume_version", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ChatMessageSerializer(serializers.ModelSerializer):
    conversation = OwnedPrimaryKeyRelatedField(model=ChatConversation, scope=_conversations_for)

    class Meta:
        model = ChatMessage
        fields = ["id", "conversation", "role", "position", "content", "created_at"]
        read_only_fields = ["id", "role", "position", "created_at"]

    def validate_content(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Message cannot be blank.")
        return value

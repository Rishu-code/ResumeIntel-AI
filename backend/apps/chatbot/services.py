"""Chat workflows.

Only user messages are stored. The assistant reply is produced by the AI layer, which is not
connected yet, so this service never writes an assistant message.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Max

from apps.chatbot.models import ChatConversation, ChatMessage
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record


@transaction.atomic
def post_user_message(*, conversation: ChatConversation, actor: Any, content: str) -> ChatMessage:
    # Lock the conversation so concurrent posts get distinct, sequential positions.
    locked = ChatConversation.objects.select_for_update().get(pk=conversation.pk)
    last = ChatMessage.objects.filter(conversation=locked).aggregate(last=Max("position"))["last"]
    message = ChatMessage.objects.create(
        conversation=locked,
        role=ChatMessage.Role.USER,
        position=(last or 0) + 1,
        content=content,
    )
    record_usage(actor, UsageRecord.Feature.CHAT_MESSAGE)
    record("chat.message_posted", actor=actor, obj=message)
    return message

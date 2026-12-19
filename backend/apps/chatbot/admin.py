from django.contrib import admin

from apps.chatbot.models import ChatConversation, ChatMessage
from core.admin_base import PrivateContentAdmin


@admin.register(ChatConversation)
class ChatConversationAdmin(PrivateContentAdmin):
    list_display = ["title", "owner", "updated_at"]
    list_select_related = ["owner"]


@admin.register(ChatMessage)
class ChatMessageAdmin(PrivateContentAdmin):
    private_fields = ("content",)
    list_display = ["conversation", "role", "position", "created_at"]
    list_filter = ["role"]

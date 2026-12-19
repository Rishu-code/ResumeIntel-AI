from django.contrib import admin

from apps.analytics.models import UserFeedback
from core.admin_base import PrivateContentAdmin


@admin.register(UserFeedback)
class UserFeedbackAdmin(PrivateContentAdmin):
    private_fields = ("message",)
    list_display = ["category", "rating", "page_path", "created_at"]
    list_filter = ["category", "rating"]

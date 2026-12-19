from django.contrib import admin

from apps.cover_letters.models import CoverLetter
from core.admin_base import PrivateContentAdmin


@admin.register(CoverLetter)
class CoverLetterAdmin(PrivateContentAdmin):
    private_fields = ("body",)
    list_display = ["title", "owner", "tone", "status", "updated_at"]
    list_filter = ["status", "tone"]

from django.contrib import admin

from apps.resumes.models import Resume, ResumeSection, ResumeVersion
from core.admin_base import PrivateContentAdmin


@admin.register(Resume)
class ResumeAdmin(PrivateContentAdmin):
    list_display = ["title", "owner", "language", "deleted_at", "created_at"]
    list_filter = ["language"]
    search_fields = ["title", "owner__email"]
    list_select_related = ["owner"]


@admin.register(ResumeVersion)
class ResumeVersionAdmin(PrivateContentAdmin):
    private_fields = ("content_text",)
    list_display = ["resume", "version_number", "source", "created_at"]
    list_filter = ["source"]
    list_select_related = ["resume"]


@admin.register(ResumeSection)
class ResumeSectionAdmin(PrivateContentAdmin):
    private_fields = ("body",)
    list_display = ["version", "kind", "position", "heading"]
    list_filter = ["kind"]

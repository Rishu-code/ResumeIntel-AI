from django.contrib import admin

from apps.jobs.models import JobDescription, JobMatch, JobRequirement, SkillGap
from core.admin_base import PrivateContentAdmin


@admin.register(JobDescription)
class JobDescriptionAdmin(PrivateContentAdmin):
    private_fields = ("raw_text",)
    list_display = ["title", "company", "owner", "created_at"]
    search_fields = ["title", "company"]
    list_select_related = ["owner"]


@admin.register(JobRequirement)
class JobRequirementAdmin(admin.ModelAdmin):
    list_display = ["job", "position", "text", "is_required", "skill"]
    list_select_related = ["job", "skill"]


@admin.register(JobMatch)
class JobMatchAdmin(PrivateContentAdmin):
    list_display = ["job", "resume_version", "status", "score"]
    list_filter = ["status"]


@admin.register(SkillGap)
class SkillGapAdmin(PrivateContentAdmin):
    list_display = ["job_match", "skill", "importance", "status"]
    list_filter = ["importance", "status"]

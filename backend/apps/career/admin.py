from django.contrib import admin

from apps.career.models import (
    CareerProfile,
    CareerRoadmap,
    ImprovementCycle,
    ImprovementGoal,
    LearningResource,
    RoadmapMilestone,
)
from core.admin_base import PrivateContentAdmin


@admin.register(CareerProfile)
class CareerProfileAdmin(PrivateContentAdmin):
    list_display = ["user", "current_title", "work_mode", "updated_at"]
    list_select_related = ["user"]
    search_fields = ["user__email"]


@admin.register(CareerRoadmap)
class CareerRoadmapAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "target_role", "status", "target_date"]
    list_filter = ["status"]
    search_fields = ["title", "owner__email"]
    list_select_related = ["owner"]


@admin.register(RoadmapMilestone)
class RoadmapMilestoneAdmin(admin.ModelAdmin):
    list_display = ["title", "roadmap", "position", "status", "due_date"]
    list_filter = ["status"]
    search_fields = ["title"]
    list_select_related = ["roadmap"]


@admin.register(LearningResource)
class LearningResourceAdmin(admin.ModelAdmin):
    list_display = ["title", "provider", "skill", "status", "http_status", "last_checked_at"]
    list_filter = ["status"]
    search_fields = ["title", "provider", "skill__name"]
    list_select_related = ["skill"]
    readonly_fields = ["status", "http_status", "last_checked_at"]


@admin.register(ImprovementGoal)
class ImprovementGoalAdmin(PrivateContentAdmin):
    list_display = ["id", "owner", "resume", "target_role", "target_score", "created_at"]
    search_fields = ["owner__email", "target_role"]
    list_select_related = ["owner", "resume"]


@admin.register(ImprovementCycle)
class ImprovementCycleAdmin(PrivateContentAdmin):
    list_display = ["goal", "position", "overall_score", "match_score", "created_at"]
    list_select_related = ["goal"]

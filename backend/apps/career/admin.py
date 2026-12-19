from django.contrib import admin

from apps.career.models import CareerProfile, CareerRoadmap, RoadmapMilestone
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

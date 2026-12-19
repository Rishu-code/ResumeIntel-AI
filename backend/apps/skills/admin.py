from django.contrib import admin

from apps.skills.models import Skill, UserSkill
from core.admin_base import PrivateContentAdmin


@admin.register(Skill)
class SkillAdmin(admin.ModelAdmin):
    list_display = ["name", "slug", "category"]
    list_filter = ["category"]
    search_fields = ["name", "slug"]
    prepopulated_fields = {"slug": ("name",)}


@admin.register(UserSkill)
class UserSkillAdmin(PrivateContentAdmin):
    list_display = ["owner", "skill", "proficiency", "source"]
    list_filter = ["source"]
    list_select_related = ["owner", "skill"]

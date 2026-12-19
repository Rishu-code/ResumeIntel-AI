from django.contrib import admin

from apps.analysis.models import (
    AgentExecution,
    ResumeAnalysis,
    ResumeEvidence,
    ResumeIssue,
    ResumeRecommendation,
    ResumeScore,
)
from core.admin_base import PrivateContentAdmin


@admin.register(ResumeAnalysis)
class ResumeAnalysisAdmin(PrivateContentAdmin):
    list_display = ["id", "owner", "status", "engine_version", "created_at", "completed_at"]
    list_filter = ["status"]
    list_select_related = ["owner"]


@admin.register(ResumeScore)
class ResumeScoreAdmin(PrivateContentAdmin):
    list_display = ["analysis", "overall", "formula_version"]


@admin.register(ResumeIssue)
class ResumeIssueAdmin(PrivateContentAdmin):
    list_display = ["analysis", "severity", "category", "rule_code"]
    list_filter = ["severity", "category"]


@admin.register(ResumeRecommendation)
class ResumeRecommendationAdmin(PrivateContentAdmin):
    private_fields = ("body",)
    list_display = ["analysis", "priority", "title", "status"]
    list_filter = ["status"]


@admin.register(ResumeEvidence)
class ResumeEvidenceAdmin(PrivateContentAdmin):
    private_fields = ("claim", "quote")
    list_display = ["analysis", "verified", "created_at"]


@admin.register(AgentExecution)
class AgentExecutionAdmin(admin.ModelAdmin):
    list_display = ["agent_name", "status", "model_name", "cost_usd", "created_at"]
    list_filter = ["status", "agent_name"]
    readonly_fields = [f.name for f in AgentExecution._meta.fields]

    def has_add_permission(self, request: object) -> bool:
        return False

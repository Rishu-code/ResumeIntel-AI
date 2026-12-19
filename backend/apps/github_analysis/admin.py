from django.contrib import admin

from apps.github_analysis.models import GitHubAnalysis
from core.admin_base import PrivateContentAdmin


@admin.register(GitHubAnalysis)
class GitHubAnalysisAdmin(PrivateContentAdmin):
    private_fields = ("findings",)
    list_display = ["username", "owner", "status", "score", "consent_version", "consent_given_at"]
    list_filter = ["status"]

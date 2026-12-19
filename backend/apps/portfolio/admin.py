from django.contrib import admin

from apps.portfolio.models import PortfolioAnalysis
from core.admin_base import PrivateContentAdmin


@admin.register(PortfolioAnalysis)
class PortfolioAnalysisAdmin(PrivateContentAdmin):
    private_fields = ("findings",)
    list_display = ["url", "owner", "status", "score", "created_at"]
    list_filter = ["status"]

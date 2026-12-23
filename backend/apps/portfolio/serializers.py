from __future__ import annotations

from rest_framework import serializers

from apps.portfolio.models import PortfolioAnalysis
from core.safe_http import UnsafeURL, check_syntax


class PortfolioAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioAnalysis
        fields = [
            "id",
            "url",
            "final_url",
            "status",
            "failure_reason",
            "findings",
            "report",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "final_url",
            "status",
            "failure_reason",
            "findings",
            "report",
            "created_at",
        ]

    def validate_url(self, value: str) -> str:
        """Refuses unsafe addresses before any request is made. DNS is checked at analysis time."""
        try:
            check_syntax(value)
        except UnsafeURL as exc:
            raise serializers.ValidationError(exc.message) from exc
        return value.strip()

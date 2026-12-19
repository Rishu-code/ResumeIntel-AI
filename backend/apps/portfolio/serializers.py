from __future__ import annotations

from rest_framework import serializers

from apps.portfolio.models import PortfolioAnalysis


class PortfolioAnalysisSerializer(serializers.ModelSerializer):
    class Meta:
        model = PortfolioAnalysis
        fields = ["id", "url", "status", "score", "findings", "created_at"]
        read_only_fields = ["id", "status", "score", "findings", "created_at"]

    def validate_url(self, value: str) -> str:
        if not value.startswith(("https://", "http://")):
            raise serializers.ValidationError("Enter a full http or https address.")
        return value

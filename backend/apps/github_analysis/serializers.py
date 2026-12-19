from __future__ import annotations

from rest_framework import serializers

from apps.github_analysis.models import GitHubAnalysis
from core.validators import validate_github_username


class GitHubAnalysisSerializer(serializers.ModelSerializer):
    username = serializers.CharField(max_length=39, validators=[validate_github_username])
    consent = serializers.BooleanField(
        write_only=True, help_text="Must be true to queue an analysis."
    )

    class Meta:
        model = GitHubAnalysis
        fields = [
            "id",
            "username",
            "consent",
            "status",
            "score",
            "findings",
            "consent_given_at",
            "consent_version",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "score",
            "findings",
            "consent_given_at",
            "consent_version",
            "created_at",
        ]

    def validate_consent(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("Consent is required before an analysis can run.")
        return value

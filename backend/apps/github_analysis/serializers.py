from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.github_analysis.models import GitHubAnalysis
from apps.jobs.models import JobDescription
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField
from core.validators import validate_github_username


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


class GitHubAnalysisSerializer(serializers.ModelSerializer):
    username = serializers.CharField(max_length=39, validators=[validate_github_username])
    consent = serializers.BooleanField(
        write_only=True, help_text="Must be true to run an analysis."
    )
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs_for, required=False, allow_null=True
    )
    resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion, scope=_versions_for, required=False, allow_null=True
    )

    class Meta:
        model = GitHubAnalysis
        fields = [
            "id",
            "username",
            "consent",
            "job",
            "resume_version",
            "status",
            "failure_reason",
            "findings",
            "report",
            "consent_given_at",
            "consent_version",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "failure_reason",
            "findings",
            "report",
            "consent_given_at",
            "consent_version",
            "created_at",
        ]

    def validate_consent(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("Consent is required before an analysis can run.")
        return value

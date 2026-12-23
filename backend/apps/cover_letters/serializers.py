from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.cover_letters.models import CoverLetter
from apps.jobs.models import JobDescription
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


class CoverLetterSerializer(serializers.ModelSerializer):
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs_for, required=False, allow_null=True
    )
    resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion, scope=_versions_for, required=False, allow_null=True
    )

    class Meta:
        model = CoverLetter
        fields = [
            "id",
            "title",
            "job",
            "resume_version",
            "body",
            "company_info",
            "tone",
            "variant",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "variant", "created_at", "updated_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        instance = self.instance
        if instance is not None and instance.status == CoverLetter.Status.FINAL:
            changed = set(attrs) - {"status"}
            if changed:
                raise serializers.ValidationError(
                    {"status": ["A final letter cannot be edited. Change it to draft first."]}
                )
        return attrs

    def validate_title(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Give the letter a title.")
        return value.strip()

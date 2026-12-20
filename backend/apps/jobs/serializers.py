from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.jobs.models import JobDescription, JobMatch, JobRequirement, SkillGap
from apps.resumes.models import ResumeVersion
from apps.skills.models import Skill
from core.fields import OwnedPrimaryKeyRelatedField


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


class JobRequirementSerializer(serializers.ModelSerializer):
    skill = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), allow_null=True, required=False
    )

    class Meta:
        model = JobRequirement
        fields = ["id", "position", "text", "is_required", "skill"]
        read_only_fields = ["id", "position"]


class RequirementInputSerializer(serializers.Serializer):
    text = serializers.CharField(max_length=500)
    is_required = serializers.BooleanField(default=True)
    skill = serializers.PrimaryKeyRelatedField(
        queryset=Skill.objects.all(), allow_null=True, required=False
    )


class JobDescriptionSerializer(serializers.ModelSerializer):
    requirements = JobRequirementSerializer(many=True, read_only=True)
    requirements_input = RequirementInputSerializer(many=True, required=False, write_only=True)

    class Meta:
        model = JobDescription
        fields = [
            "id",
            "title",
            "company",
            "source_url",
            "raw_text",
            "requirements",
            "requirements_input",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "requirements", "created_at", "updated_at"]

    def validate_raw_text(self, value: str) -> str:
        if not value.strip():
            raise serializers.ValidationError("Paste the job description text.")
        return value


class JobMatchSerializer(serializers.ModelSerializer):
    job = OwnedPrimaryKeyRelatedField(model=JobDescription, scope=_jobs_for)
    resume_version = OwnedPrimaryKeyRelatedField(model=ResumeVersion, scope=_versions_for)

    class Meta:
        model = JobMatch
        fields = [
            "id",
            "job",
            "resume_version",
            "status",
            "score",
            "matched_terms",
            "missing_terms",
            "rubric_version",
            "result",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "score",
            "matched_terms",
            "missing_terms",
            "rubric_version",
            "result",
            "created_at",
            "updated_at",
        ]


class JobCompareRequestSerializer(serializers.Serializer):
    job_ids = serializers.ListField(child=serializers.UUIDField(), min_length=2, max_length=10)
    resume_version = OwnedPrimaryKeyRelatedField(model=ResumeVersion, scope=_versions_for)

    def validate_job_ids(self, value: list[Any]) -> list[Any]:
        if len(set(value)) != len(value):
            raise serializers.ValidationError("Each job appears once.")
        return value


class SkillGapSerializer(serializers.ModelSerializer):
    skill_name = serializers.CharField(source="skill.name", read_only=True)

    class Meta:
        model = SkillGap
        fields = ["id", "job_match", "skill", "skill_name", "importance", "status", "created_at"]
        read_only_fields = fields

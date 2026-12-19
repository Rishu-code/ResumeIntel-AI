from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.analysis.models import (
    AgentExecution,
    ResumeAnalysis,
    ResumeIssue,
    ResumeRecommendation,
)
from apps.jobs.models import JobDescription
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user, resume__deleted_at__isnull=True)


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


class ResumeIssueSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeIssue
        fields = [
            "id",
            "issue_id",
            "severity",
            "category",
            "rule_code",
            "confidence",
            "message",
            "explanation",
            "suggestion",
            "source_text",
            "evidence_ref",
            "score_impact",
            "section",
        ]
        read_only_fields = fields


class ResumeRecommendationSerializer(serializers.ModelSerializer):
    class Meta:
        model = ResumeRecommendation
        fields = ["id", "priority", "title", "body", "status", "issue"]
        read_only_fields = ["id", "priority", "title", "body", "issue"]


class ResumeAnalysisSerializer(serializers.ModelSerializer):
    resume_version = OwnedPrimaryKeyRelatedField(model=ResumeVersion, scope=_versions_for)
    target_job = OwnedPrimaryKeyRelatedField(
        model=JobDescription,
        scope=_jobs_for,
        required=False,
        allow_null=True,
    )
    score = serializers.SerializerMethodField()
    issues = serializers.SerializerMethodField()
    recommendations = serializers.SerializerMethodField()

    class Meta:
        model = ResumeAnalysis
        fields = [
            "id",
            "resume_version",
            "target_job",
            "status",
            "engine_version",
            "error_code",
            "started_at",
            "completed_at",
            "score",
            "issues",
            "recommendations",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "engine_version",
            "error_code",
            "started_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]

    def get_score(self, obj: ResumeAnalysis) -> dict[str, Any] | None:
        if not hasattr(obj, "score"):
            return None
        return {
            "overall": obj.score.overall,
            "category_scores": obj.score.category_scores,
            "formula_version": obj.score.formula_version,
            "confidence": obj.score.confidence,
            "methodology": obj.score.methodology,
        }

    def get_issues(self, obj: ResumeAnalysis) -> list[dict[str, Any]]:
        return ResumeIssueSerializer(obj.issues.all(), many=True).data

    def get_recommendations(self, obj: ResumeAnalysis) -> list[dict[str, Any]]:
        return ResumeRecommendationSerializer(obj.recommendations.all(), many=True).data


class AgentExecutionSerializer(serializers.ModelSerializer):
    class Meta:
        model = AgentExecution
        fields = [
            "id",
            "agent_name",
            "status",
            "model_name",
            "input_tokens",
            "output_tokens",
            "cost_usd",
            "error_summary",
            "started_at",
            "finished_at",
            "created_at",
        ]
        read_only_fields = fields

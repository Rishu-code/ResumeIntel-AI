"""Request serializers for the practice interview and recruiter simulation endpoints."""

from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.interviews.models import InterviewQuestion, RecruiterSimulation
from apps.interviews.plans import QUESTION_COUNT
from apps.jobs.models import JobDescription
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


def _versions_for(user: Any) -> Any:
    return ResumeVersion.objects.filter(resume__owner=user)


def _questions_for(user: Any) -> Any:
    return InterviewQuestion.objects.filter(session__owner=user)


class StartInterviewSerializer(serializers.Serializer):
    INTERVIEW_TYPES = (
        "hr",
        "technical",
        "behavioral",
        "project",
        "fresher",
        "role_specific",
    )
    role_title = serializers.CharField(max_length=120, required=False, allow_blank=True)
    interview_type = serializers.ChoiceField(choices=INTERVIEW_TYPES, default="behavioral")
    difficulty = serializers.ChoiceField(choices=tuple(QUESTION_COUNT), default="medium")
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs_for, required=False, allow_null=True
    )
    resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion, scope=_versions_for, required=False, allow_null=True
    )
    voice = serializers.BooleanField(default=False)
    voice_consent = serializers.BooleanField(default=False)

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if not attrs.get("role_title"):
            job = attrs.get("job")
            if job is None:
                raise serializers.ValidationError(
                    {"role_title": ["Give the role title, or choose a job."]}
                )
            attrs["role_title"] = job.title[:120]
        return attrs


class AnswerSerializer(serializers.Serializer):
    question = OwnedPrimaryKeyRelatedField(model=InterviewQuestion, scope=_questions_for)
    text = serializers.CharField(max_length=5000)
    elapsed_seconds = serializers.IntegerField(
        min_value=0, max_value=3600, required=False, allow_null=True, default=None
    )
    input_mode = serializers.ChoiceField(choices=("text", "voice"), default="text")


class RecruiterSimulationSerializer(serializers.ModelSerializer):
    resume_version = OwnedPrimaryKeyRelatedField(model=ResumeVersion, scope=_versions_for)
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs_for, required=False, allow_null=True
    )

    class Meta:
        model = RecruiterSimulation
        fields = ["id", "mode", "resume_version", "job", "result", "rubric_version", "created_at"]
        read_only_fields = ["id", "result", "rubric_version", "created_at"]

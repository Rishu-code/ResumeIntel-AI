from __future__ import annotations

from typing import Any

from rest_framework import serializers

from apps.interviews.models import (
    InterviewAnswer,
    InterviewFeedback,
    InterviewQuestion,
    InterviewSession,
)
from apps.jobs.models import JobDescription
from apps.resumes.models import ResumeVersion
from core.fields import OwnedPrimaryKeyRelatedField


def _jobs_for(user: Any) -> Any:
    return JobDescription.objects.filter(owner=user)


def _sessions_for(user: Any) -> Any:
    return InterviewSession.objects.filter(owner=user)


def _questions_for(user: Any) -> Any:
    return InterviewQuestion.objects.filter(session__owner=user)


class InterviewSessionSerializer(serializers.ModelSerializer):
    job = OwnedPrimaryKeyRelatedField(
        model=JobDescription, scope=_jobs_for, required=False, allow_null=True
    )
    question_count = serializers.SerializerMethodField()

    class Meta:
        model = InterviewSession
        fields = [
            "id",
            "job",
            "role_title",
            "difficulty",
            "status",
            "started_at",
            "completed_at",
            "question_count",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "status",
            "started_at",
            "completed_at",
            "created_at",
            "updated_at",
        ]

    def get_question_count(self, obj: InterviewSession) -> int:
        return obj.questions.count()


class InterviewQuestionSerializer(serializers.ModelSerializer):
    session = OwnedPrimaryKeyRelatedField(model=InterviewSession, scope=_sessions_for)
    position = serializers.IntegerField(min_value=1, required=False)

    class Meta:
        model = InterviewQuestion
        fields = ["id", "session", "position", "category", "text", "created_at"]
        read_only_fields = ["id", "created_at"]

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        session = attrs.get("session", getattr(self.instance, "session", None))
        position = attrs.get("position")
        if session is not None and position is not None:
            clash = InterviewQuestion.objects.filter(session=session, position=position)
            if self.instance is not None:
                clash = clash.exclude(pk=self.instance.pk)
            if clash.exists():
                raise serializers.ValidationError(
                    {"position": ["This session already has a question at this position."]}
                )
        return attrs


class InterviewAnswerSerializer(serializers.ModelSerializer):
    question = OwnedPrimaryKeyRelatedField(model=InterviewQuestion, scope=_questions_for)

    class Meta:
        model = InterviewAnswer
        fields = ["id", "question", "text", "word_count", "created_at"]
        read_only_fields = ["id", "word_count", "created_at"]


def _lines(text: str) -> list[str]:
    """The model stores one item per line. The API returns a list, as the frontend expects."""
    return [line for line in text.splitlines() if line.strip()]


class InterviewFeedbackSerializer(serializers.ModelSerializer):
    answer = serializers.UUIDField(source="answer_id", read_only=True)
    strengths = serializers.SerializerMethodField()
    improvements = serializers.SerializerMethodField()

    def get_strengths(self, obj: InterviewFeedback) -> list[str]:
        return _lines(obj.strengths)

    def get_improvements(self, obj: InterviewFeedback) -> list[str]:
        return _lines(obj.improvements)

    class Meta:
        model = InterviewFeedback
        fields = [
            "id",
            "answer",
            "score",
            "strengths",
            "improvements",
            "breakdown",
            "rubric_version",
            "created_at",
        ]
        read_only_fields = fields


class GenerateQuestionsSerializer(serializers.Serializer):
    count = serializers.IntegerField(min_value=1, max_value=12, default=8)
    resume_version = OwnedPrimaryKeyRelatedField(
        model=ResumeVersion,
        scope=lambda user: ResumeVersion.objects.filter(resume__owner=user),
        required=False,
        allow_null=True,
    )

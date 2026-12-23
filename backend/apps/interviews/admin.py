from django.contrib import admin

from apps.interviews.models import (
    InterviewAnswer,
    InterviewFeedback,
    InterviewQuestion,
    InterviewSession,
    RecruiterSimulation,
)
from core.admin_base import PrivateContentAdmin


@admin.register(InterviewSession)
class InterviewSessionAdmin(PrivateContentAdmin):
    list_display = ["role_title", "owner", "difficulty", "status", "created_at"]
    list_filter = ["status", "difficulty"]
    list_select_related = ["owner"]


@admin.register(InterviewQuestion)
class InterviewQuestionAdmin(admin.ModelAdmin):
    list_display = ["session", "position", "category", "text"]
    list_select_related = ["session"]


@admin.register(InterviewAnswer)
class InterviewAnswerAdmin(PrivateContentAdmin):
    private_fields = ("text",)
    list_display = ["question", "owner", "word_count", "created_at"]


@admin.register(InterviewFeedback)
class InterviewFeedbackAdmin(PrivateContentAdmin):
    private_fields = ("strengths", "improvements")
    list_display = ["answer", "owner", "score"]


@admin.register(RecruiterSimulation)
class RecruiterSimulationAdmin(PrivateContentAdmin):
    private_fields = ("result",)
    list_display = ["mode", "owner", "rubric_version", "created_at"]
    list_filter = ["mode"]
    list_select_related = ["owner"]

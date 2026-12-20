from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_not_blank_text


class InterviewSession(TimeStampedModel):
    class Difficulty(models.TextChoices):
        EASY = "easy", "Easy"
        MEDIUM = "medium", "Medium"
        HARD = "hard", "Hard"

    class Status(models.TextChoices):
        PLANNED = "planned", "Planned"
        IN_PROGRESS = "in_progress", "In progress"
        COMPLETED = "completed", "Completed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interview_sessions",
    )
    job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview_sessions",
    )
    role_title = models.CharField(max_length=120)
    difficulty = models.CharField(
        max_length=8, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "status"], name="interview_owner_status_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(completed_at__isnull=True) | Q(started_at__isnull=False),
                name="interview_completed_has_start",
            ),
        ]

    def __str__(self) -> str:
        return f"Interview for {self.role_title}"


class InterviewQuestion(TimeStampedModel):
    session = models.ForeignKey(
        InterviewSession,
        on_delete=models.CASCADE,
        related_name="questions",
    )
    position = models.PositiveIntegerField()
    category = models.CharField(max_length=40, blank=True)
    text = models.CharField(max_length=1000, validators=[validate_not_blank_text])

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(
                fields=["session", "position"], name="unique_question_position"
            ),
        ]

    def __str__(self) -> str:
        return self.text[:60]


class InterviewAnswer(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interview_answers",
    )
    question = models.OneToOneField(
        InterviewQuestion,
        on_delete=models.CASCADE,
        related_name="answer",
    )
    text = models.TextField(max_length=5000, validators=[validate_not_blank_text])
    word_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Answer to {self.question_id}"


class InterviewFeedback(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="interview_feedback",
    )
    answer = models.OneToOneField(
        InterviewAnswer,
        on_delete=models.CASCADE,
        related_name="feedback",
    )
    score = models.PositiveSmallIntegerField(validators=[MaxValueValidator(10)])
    strengths = models.TextField(blank=True, max_length=2000)
    improvements = models.TextField(blank=True, max_length=2000)
    breakdown = models.JSONField(default=dict, blank=True)
    rubric_version = models.CharField(max_length=16, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=Q(score__gte=0) & Q(score__lte=10),
                name="interview_feedback_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Feedback {self.score}/10"

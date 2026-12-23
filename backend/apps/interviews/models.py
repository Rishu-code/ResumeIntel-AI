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

    class InterviewType(models.TextChoices):
        HR = "hr", "HR interview"
        TECHNICAL = "technical", "Technical interview"
        BEHAVIORAL = "behavioral", "Behavioural interview"
        PROJECT = "project", "Project-based interview"
        FRESHER = "fresher", "Fresher interview"
        ROLE_SPECIFIC = "role_specific", "Role-specific interview"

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
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="interview_sessions",
    )
    role_title = models.CharField(max_length=120)
    interview_type = models.CharField(
        max_length=16, choices=InterviewType.choices, default=InterviewType.BEHAVIORAL
    )
    difficulty = models.CharField(
        max_length=8, choices=Difficulty.choices, default=Difficulty.MEDIUM
    )
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PLANNED)
    voice_enabled = models.BooleanField(default=False)
    voice_consent_at = models.DateTimeField(null=True, blank=True)
    transcript_deleted_at = models.DateTimeField(null=True, blank=True)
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
    # Adaptive follow-ups point at the main question they follow (Phase 18).
    parent = models.ForeignKey(
        "self",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="follow_ups",
    )
    skill = models.CharField(max_length=60, blank=True)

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
    input_mode = models.CharField(
        max_length=8,
        choices=[("text", "Typed"), ("voice", "Spoken and converted in the browser")],
        default="text",
    )
    elapsed_seconds = models.PositiveIntegerField(null=True, blank=True)
    timed_out = models.BooleanField(default=False)

    class Meta:
        ordering = ["created_at"]

    def __str__(self) -> str:
        return f"Answer to {self.question_id}"


class RecruiterSimulation(TimeStampedModel):
    """One AI recruiter simulation: fixed-rule feedback on a resume, optionally against a job.
    It is a practice simulation. It never records a hiring decision."""

    class Mode(models.TextChoices):
        HR = "hr", "HR recruiter"
        TECHNICAL = "technical", "Technical recruiter"
        HIRING_MANAGER = "hiring_manager", "Hiring manager"
        STARTUP = "startup", "Startup recruiter"
        ENTERPRISE = "enterprise", "Enterprise recruiter"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="recruiter_simulations",
    )
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.CASCADE,
        related_name="recruiter_simulations",
    )
    job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="recruiter_simulations",
    )
    mode = models.CharField(max_length=16, choices=Mode.choices)
    result = models.JSONField(default=dict, blank=True)
    rubric_version = models.CharField(max_length=16, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"Recruiter simulation ({self.mode})"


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

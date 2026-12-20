from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxLengthValidator, MaxValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_not_blank_text


class JobDescription(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_descriptions",
    )
    title = models.CharField(max_length=200)
    company = models.CharField(max_length=200, blank=True)
    source_url = models.URLField(max_length=500, blank=True)
    raw_text = models.TextField(
        validators=[validate_not_blank_text, MaxLengthValidator(50_000)],
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "created_at"], name="job_owner_created_idx")]

    def __str__(self) -> str:
        return self.title


class JobRequirement(TimeStampedModel):
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name="requirements")
    position = models.PositiveIntegerField()
    text = models.CharField(max_length=500, validators=[validate_not_blank_text])
    is_required = models.BooleanField(default=True)
    skill = models.ForeignKey(
        "skills.Skill",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="job_requirements",
    )

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["job", "position"], name="unique_requirement_position"),
        ]

    def __str__(self) -> str:
        return self.text[:60]


class JobMatch(TimeStampedModel):
    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="job_matches",
    )
    job = models.ForeignKey(JobDescription, on_delete=models.CASCADE, related_name="matches")
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.CASCADE,
        related_name="job_matches",
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    matched_terms = models.JSONField(default=list, blank=True)
    missing_terms = models.JSONField(default=list, blank=True)
    rubric_version = models.CharField(max_length=16, blank=True)
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["job", "resume_version"], name="unique_match_per_job_and_version"
            ),
            models.CheckConstraint(
                condition=Q(score__isnull=True) | Q(score__lte=100),
                name="job_match_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"Match {self.job_id} / {self.resume_version_id}"


class SkillGap(TimeStampedModel):
    class Importance(models.TextChoices):
        LOW = "low", "Low"
        MEDIUM = "medium", "Medium"
        HIGH = "high", "High"

    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="skill_gaps",
    )
    job_match = models.ForeignKey(JobMatch, on_delete=models.CASCADE, related_name="skill_gaps")
    skill = models.ForeignKey("skills.Skill", on_delete=models.PROTECT, related_name="skill_gaps")
    importance = models.CharField(max_length=8, choices=Importance.choices)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.OPEN)

    class Meta:
        ordering = ["-importance", "skill__name"]
        constraints = [
            models.UniqueConstraint(fields=["job_match", "skill"], name="unique_gap_per_match"),
        ]

    def __str__(self) -> str:
        return f"Gap {self.skill_id} ({self.importance})"

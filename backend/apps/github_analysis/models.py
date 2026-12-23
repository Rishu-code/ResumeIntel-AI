from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_github_username


class GitHubAnalysis(TimeStampedModel):
    """Profile consistency analysis. Requires recorded consent before it can be created."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="github_analyses",
    )
    username = models.CharField(max_length=39, validators=[validate_github_username])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.QUEUED)
    failure_reason = models.CharField(max_length=40, blank=True)
    consent_given_at = models.DateTimeField()
    consent_version = models.CharField(max_length=16)
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="github_analyses",
    )
    job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="github_analyses",
    )
    # No score: repository counts and activity are not measures of ability (see rules.py).
    score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    findings = models.JSONField(default=list, blank=True)
    report = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "created_at"], name="github_owner_created_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(score__isnull=True) | Q(score__lte=100),
                name="github_score_range",
            ),
        ]

    def __str__(self) -> str:
        return f"GitHub analysis of {self.username}"

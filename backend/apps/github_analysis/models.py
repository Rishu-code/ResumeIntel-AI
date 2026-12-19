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
    consent_given_at = models.DateTimeField()
    consent_version = models.CharField(max_length=16)
    score = models.PositiveSmallIntegerField(
        null=True, blank=True, validators=[MaxValueValidator(100)]
    )
    findings = models.JSONField(default=list, blank=True)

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

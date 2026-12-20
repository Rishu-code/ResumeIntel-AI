from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel


class OptimizationRun(TimeStampedModel):
    """One pipeline run over one resume version. Holds suggestions and, once applied, the result."""

    class Status(models.TextChoices):
        COMPLETED = "completed", "Completed"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="optimization_runs"
    )
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion", on_delete=models.CASCADE, related_name="optimization_runs"
    )
    status = models.CharField(max_length=10, choices=Status.choices)
    pipeline_version = models.CharField(max_length=16)
    methodology = models.JSONField(default=dict, blank=True)
    result_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="optimization_sources",
    )
    applied_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(result_version__isnull=False) | Q(applied_at__isnull=False),
                name="optimization_applied_has_date",
            ),
        ]


class OptimizationSuggestion(TimeStampedModel):
    class Decision(models.TextChoices):
        PENDING = "pending", "Pending"
        ACCEPTED = "accepted", "Accepted"
        EDITED = "edited", "Edited"
        REJECTED = "rejected", "Rejected"

    run = models.ForeignKey(OptimizationRun, on_delete=models.CASCADE, related_name="suggestions")
    position = models.PositiveIntegerField()
    original_text = models.TextField()
    proposed_text = models.TextField()
    critic_status = models.CharField(max_length=20)
    critic_reasons = models.JSONField(default=list, blank=True)
    issue_ids = models.JSONField(default=list, blank=True)
    origin = models.CharField(max_length=16)
    decision = models.CharField(max_length=10, choices=Decision.choices, default=Decision.PENDING)
    final_text = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["run", "position"], name="unique_suggestion_position"),
            models.CheckConstraint(
                condition=Q(decision="pending") | Q(decided_at__isnull=False),
                name="suggestion_decided_has_date",
            ),
        ]

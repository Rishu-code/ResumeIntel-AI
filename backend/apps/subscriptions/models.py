from __future__ import annotations

from django.conf import settings
from django.db import models
from django.db.models import F, Q

from core.models import TimeStampedModel


class Subscription(TimeStampedModel):
    class Plan(models.TextChoices):
        FREE = "free", "Free"
        PRO = "pro", "Pro"
        PREMIUM = "premium", "Premium"

    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        CANCELLED = "cancelled", "Cancelled"
        PAST_DUE = "past_due", "Past due"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="subscriptions",
    )
    plan = models.CharField(max_length=8, choices=Plan.choices, default=Plan.FREE)
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.ACTIVE)
    current_period_start = models.DateTimeField(null=True, blank=True)
    current_period_end = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner"],
                condition=Q(status="active"),
                name="one_active_subscription_per_owner",
            ),
            models.CheckConstraint(
                condition=Q(current_period_start__isnull=True)
                | Q(current_period_end__isnull=True)
                | Q(current_period_end__gt=F("current_period_start")),
                name="subscription_period_ordered",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.plan} ({self.status})"


class UsageRecord(TimeStampedModel):
    class Feature(models.TextChoices):
        RESUME_ANALYSIS = "resume_analysis", "Resume analysis"
        JOB_MATCH = "job_match", "Job match"
        COVER_LETTER = "cover_letter", "Cover letter"
        INTERVIEW_SESSION = "interview_session", "Interview session"
        CHAT_MESSAGE = "chat_message", "Chat message"
        GITHUB_ANALYSIS = "github_analysis", "GitHub analysis"
        PORTFOLIO_ANALYSIS = "portfolio_analysis", "Portfolio analysis"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="usage_records",
    )
    feature = models.CharField(max_length=20, choices=Feature.choices)
    period_start = models.DateField()
    count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-period_start", "feature"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "feature", "period_start"],
                name="unique_usage_per_period",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.feature} {self.period_start} x{self.count}"

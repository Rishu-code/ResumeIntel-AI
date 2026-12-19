from __future__ import annotations

from django.conf import settings
from django.db import models

from core.models import TimeStampedModel


class Notification(TimeStampedModel):
    class Kind(models.TextChoices):
        ANALYSIS_READY = "analysis_ready", "Analysis ready"
        MATCH_READY = "match_ready", "Match ready"
        INTERVIEW = "interview", "Interview"
        BILLING = "billing", "Billing"
        SYSTEM = "system", "System"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="notifications",
    )
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.SYSTEM)
    title = models.CharField(max_length=160)
    body = models.CharField(max_length=500, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["owner", "read_at"], name="notif_owner_read_idx"),
            models.Index(fields=["owner", "-created_at"], name="notif_owner_created_idx"),
        ]

    def __str__(self) -> str:
        return self.title

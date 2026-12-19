from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_not_blank_text, validate_url_path


class UserFeedback(TimeStampedModel):
    """Feedback written by a user. Kept anonymous if the account is deleted."""

    class Category(models.TextChoices):
        BUG = "bug", "Bug"
        IDEA = "idea", "Idea"
        PRAISE = "praise", "Praise"
        OTHER = "other", "Other"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="feedback_entries",
    )
    category = models.CharField(max_length=8, choices=Category.choices, default=Category.OTHER)
    message = models.TextField(max_length=2000, validators=[validate_not_blank_text])
    page_path = models.CharField(max_length=255, blank=True, validators=[validate_url_path])
    rating = models.PositiveSmallIntegerField(
        null=True,
        blank=True,
        validators=[MinValueValidator(1), MaxValueValidator(5)],
    )

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "created_at"], name="feedback_owner_created_idx")]
        constraints = [
            models.CheckConstraint(
                condition=Q(rating__isnull=True) | (Q(rating__gte=1) & Q(rating__lte=5)),
                name="feedback_rating_range",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.category}: {self.message[:40]}"

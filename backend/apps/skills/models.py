from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_slug_format


class Skill(TimeStampedModel):
    """Public skill catalogue. Users reference skills; they do not own them."""

    class Category(models.TextChoices):
        TECHNICAL = "technical", "Technical"
        TOOL = "tool", "Tool"
        LANGUAGE = "language", "Programming language"
        SOFT = "soft", "Soft skill"
        DOMAIN = "domain", "Domain knowledge"
        CERTIFICATION = "certification", "Certification"

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, validators=[validate_slug_format])
    category = models.CharField(max_length=16, choices=Category.choices)
    aliases = models.JSONField(default=list, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class UserSkill(TimeStampedModel):
    class Source(models.TextChoices):
        SELF_REPORTED = "self_reported", "Self reported"
        RESUME_EXTRACTED = "resume_extracted", "Extracted from resume"
        VERIFIED = "verified", "Verified"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="user_skills",
    )
    skill = models.ForeignKey(Skill, on_delete=models.PROTECT, related_name="user_skills")
    proficiency = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(5)]
    )
    years_used = models.DecimalField(max_digits=4, decimal_places=1, null=True, blank=True)
    source = models.CharField(max_length=16, choices=Source.choices, default=Source.SELF_REPORTED)

    class Meta:
        ordering = ["skill__name"]
        constraints = [
            models.UniqueConstraint(fields=["owner", "skill"], name="unique_user_skill"),
            models.CheckConstraint(
                condition=Q(proficiency__gte=1) & Q(proficiency__lte=5),
                name="user_skill_proficiency_range",
            ),
            models.CheckConstraint(
                condition=Q(years_used__isnull=True) | Q(years_used__gte=0),
                name="user_skill_years_non_negative",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.skill_id} ({self.proficiency}/5)"

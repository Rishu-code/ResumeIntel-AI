from __future__ import annotations

from django.conf import settings
from django.core.validators import MaxLengthValidator
from django.db import models

from core.models import TimeStampedModel


class CoverLetter(TimeStampedModel):
    class Tone(models.TextChoices):
        PROFESSIONAL = "professional", "Professional"
        FORMAL = "formal", "Formal"
        CONCISE = "concise", "Concise"
        ENTHUSIASTIC = "enthusiastic", "Enthusiastic"
        FRESHER = "fresher", "Fresher"
        EXPERIENCED = "experienced", "Experienced professional"

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        FINAL = "final", "Final"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="cover_letters",
    )
    title = models.CharField(max_length=200)
    job = models.ForeignKey(
        "jobs.JobDescription",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cover_letters",
    )
    resume_version = models.ForeignKey(
        "resumes.ResumeVersion",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="cover_letters",
    )
    body = models.TextField(blank=True, validators=[MaxLengthValidator(20_000)])
    # Company details typed by the user. Only these sentences may be quoted about the company.
    company_info = models.TextField(blank=True, validators=[MaxLengthValidator(2000)])
    tone = models.CharField(max_length=12, choices=Tone.choices, default=Tone.PROFESSIONAL)
    # Which wording the current body uses. Regenerating moves to the next one; facts stay the same.
    variant = models.PositiveSmallIntegerField(default=0)
    status = models.CharField(max_length=8, choices=Status.choices, default=Status.DRAFT)

    class Meta:
        ordering = ["-updated_at"]
        indexes = [models.Index(fields=["owner", "-updated_at"], name="cover_owner_updated_idx")]

    def __str__(self) -> str:
        return self.title

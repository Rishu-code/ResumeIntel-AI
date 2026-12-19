"""Resumes are stored as versions. A version's text is immutable once saved."""

from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.validators import MaxLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from core.models import AppendOnlyMixin, TimeStampedModel, UUIDModel
from core.validators import validate_not_blank_text

MAX_RESUME_TEXT_CHARS = 200_000


class ActiveResumeManager(models.Manager["Resume"]):
    def get_queryset(self) -> models.QuerySet[Resume]:
        return super().get_queryset().filter(deleted_at__isnull=True)


class Resume(TimeStampedModel):
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="resumes",
    )
    title = models.CharField(max_length=200, validators=[validate_not_blank_text])
    language = models.CharField(max_length=10, default="en")
    deleted_at = models.DateTimeField(null=True, blank=True, db_index=True)

    objects = ActiveResumeManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["owner", "created_at"], name="resume_owner_created_idx")]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "title"],
                condition=Q(deleted_at__isnull=True),
                name="unique_active_resume_title_per_owner",
            ),
        ]

    def __str__(self) -> str:
        return self.title

    def soft_delete(self) -> None:
        self.deleted_at = timezone.now()
        self.save(update_fields=["deleted_at", "updated_at"])


class ResumeVersion(AppendOnlyMixin, UUIDModel):
    class Source(models.TextChoices):
        PASTED_TEXT = "pasted_text", "Pasted text"
        MANUAL_EDIT = "manual_edit", "Manual edit"
        REWRITE_ACCEPTED = "rewrite_accepted", "Accepted rewrite"

    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name="versions")
    version_number = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    source = models.CharField(max_length=16, choices=Source.choices)
    content_text = models.TextField(
        validators=[validate_not_blank_text, MaxLengthValidator(MAX_RESUME_TEXT_CHARS)]
    )
    content_sha256 = models.CharField(max_length=64, editable=False)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="resume_versions_created",
    )
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-version_number"]
        constraints = [
            models.UniqueConstraint(
                fields=["resume", "version_number"], name="unique_resume_version_number"
            ),
        ]

    def save(self, *args: object, **kwargs: object) -> None:
        if self._state.adding:
            self.content_sha256 = hashlib.sha256(self.content_text.encode("utf-8")).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self) -> str:
        return f"{self.resume_id} v{self.version_number}"


class ResumeSection(UUIDModel):
    class Kind(models.TextChoices):
        SUMMARY = "summary", "Summary"
        EXPERIENCE = "experience", "Experience"
        EDUCATION = "education", "Education"
        SKILLS = "skills", "Skills"
        PROJECTS = "projects", "Projects"
        CERTIFICATIONS = "certifications", "Certifications"
        OTHER = "other", "Other"

    version = models.ForeignKey(ResumeVersion, on_delete=models.CASCADE, related_name="sections")
    kind = models.CharField(max_length=16, choices=Kind.choices, default=Kind.OTHER)
    heading = models.CharField(max_length=120, blank=True)
    body = models.TextField(blank=True, validators=[MaxLengthValidator(20_000)])
    position = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["position"]
        constraints = [
            models.UniqueConstraint(fields=["version", "position"], name="unique_section_position"),
        ]

    def __str__(self) -> str:
        return f"{self.kind} #{self.position}"

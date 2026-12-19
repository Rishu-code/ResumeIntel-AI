"""Resumes are stored as versions. A version's text is immutable once saved."""

from __future__ import annotations

import hashlib
import uuid

from django.conf import settings
from django.core.validators import MaxLengthValidator, MinValueValidator
from django.db import models
from django.db.models import Q
from django.utils import timezone

from apps.resumes.storage import private_resume_storage
from core.models import AppendOnlyMixin, TimeStampedModel, UUIDModel
from core.validators import validate_not_blank_text

MAX_RESUME_TEXT_CHARS = 200_000


def resume_upload_path(instance: ResumeFile, filename: str) -> str:
    """Server-generated name under the owner's folder. The client's file name is never used."""
    return f"{instance.owner_id}/{uuid.uuid4().hex}.{instance.extension}"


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
        UPLOAD_PARSED = "upload_parsed", "Parsed from uploaded file"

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
        OBJECTIVE = "objective", "Career objective"
        PROJECTS = "projects", "Projects"
        CERTIFICATIONS = "certifications", "Certifications"
        SOFT_SKILLS = "soft_skills", "Soft skills"
        ACHIEVEMENTS = "achievements", "Achievements"
        LANGUAGES = "languages", "Languages"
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


class ResumeFile(TimeStampedModel):
    """The original uploaded document. Stored privately; deleted when the resume is deleted."""

    class Format(models.TextChoices):
        PDF = "pdf", "PDF"
        DOCX = "docx", "DOCX"
        TXT = "txt", "Plain text"

    resume = models.OneToOneField(Resume, on_delete=models.CASCADE, related_name="source_file")
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resume_files"
    )
    file = models.FileField(
        upload_to=resume_upload_path,
        storage=private_resume_storage,
        max_length=255,
        null=True,
        blank=True,
    )
    original_name = models.CharField(max_length=120)
    extension = models.CharField(max_length=4, choices=Format.choices)
    declared_content_type = models.CharField(max_length=100, blank=True)
    size_bytes = models.PositiveIntegerField()
    sha256 = models.CharField(max_length=64, editable=False)
    deleted_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.original_name


class ResumeParseJob(TimeStampedModel):
    """Tracks one parse run so the client can poll its state and progress."""

    class Status(models.TextChoices):
        QUEUED = "queued", "Queued"
        RUNNING = "running", "Running"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="resume_parse_jobs"
    )
    resume = models.ForeignKey(Resume, on_delete=models.CASCADE, related_name="parse_jobs")
    source_file = models.ForeignKey(
        ResumeFile, on_delete=models.SET_NULL, null=True, blank=True, related_name="parse_jobs"
    )
    version = models.ForeignKey(
        ResumeVersion,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="parse_jobs",
    )
    status = models.CharField(
        max_length=16, choices=Status.choices, default=Status.QUEUED, db_index=True
    )
    progress = models.PositiveSmallIntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxLengthValidator(100)],
    )
    error_code = models.CharField(max_length=40, blank=True)
    error_message = models.CharField(max_length=300, blank=True)
    task_id = models.CharField(max_length=64, blank=True)
    started_at = models.DateTimeField(null=True, blank=True)
    finished_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["resume", "status"], name="parse_job_resume_status_idx")]

    def __str__(self) -> str:
        return f"{self.resume_id} {self.status}"


class ResumeParseResult(UUIDModel):
    """The validated structured output of one parse, linked to the version it created."""

    version = models.OneToOneField(
        ResumeVersion, on_delete=models.CASCADE, related_name="parse_result"
    )
    data = models.JSONField(default=dict)
    pages = models.JSONField(default=list)
    overall_confidence = models.FloatField(default=0.0)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"parse of {self.version_id}"

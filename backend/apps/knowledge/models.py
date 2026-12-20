from __future__ import annotations

from django.core.validators import MaxLengthValidator
from django.db import models
from django.db.models import Q

from core.models import TimeStampedModel
from core.validators import validate_not_blank_text


class KnowledgeSource(TimeStampedModel):
    """A document the knowledge base may quote. The slug is the citation ID shown to users."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        APPROVED = "approved", "Approved"

    slug = models.SlugField(max_length=100, unique=True)
    title = models.CharField(max_length=200, validators=[validate_not_blank_text])
    publisher = models.CharField(max_length=200, blank=True)
    url = models.URLField(max_length=500, blank=True)
    licence = models.CharField(
        max_length=200,
        validators=[validate_not_blank_text],
        help_text="Required before ingest. Record the licence that allows this use.",
    )
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["slug"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(status="approved") | Q(approved_at__isnull=False),
                name="knowledge_approved_has_date",
            ),
        ]

    def __str__(self) -> str:
        return self.slug


class KnowledgeChunk(TimeStampedModel):
    source = models.ForeignKey(KnowledgeSource, on_delete=models.CASCADE, related_name="chunks")
    position = models.PositiveIntegerField()
    text = models.TextField(validators=[validate_not_blank_text, MaxLengthValidator(4000)])

    class Meta:
        ordering = ["source__slug", "position"]
        constraints = [
            models.UniqueConstraint(fields=["source", "position"], name="unique_chunk_position"),
        ]

    def __str__(self) -> str:
        return f"{self.source_id}#{self.position}"

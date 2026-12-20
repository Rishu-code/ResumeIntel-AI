from __future__ import annotations

from typing import Any

from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import F, Q

from core.models import TimeStampedModel
from core.validators import validate_slug_format, validate_url_path

FAQ_MIN = 2
FAQ_MAX = 10
FAQ_QUESTION_MAX = 200
FAQ_ANSWER_MAX = 1000


def validate_faq(value: Any) -> None:
    """A role page needs 2 to 10 question and answer pairs, each with text."""
    if not isinstance(value, list) or not FAQ_MIN <= len(value) <= FAQ_MAX:
        raise ValidationError(f"Add between {FAQ_MIN} and {FAQ_MAX} FAQ entries.")
    for index, item in enumerate(value, start=1):
        if not isinstance(item, dict) or set(item) != {"question", "answer"}:
            raise ValidationError(f"FAQ entry {index} needs a question and an answer.")
        question, answer = item["question"], item["answer"]
        if not isinstance(question, str) or not question.strip():
            raise ValidationError(f"FAQ entry {index} has no question.")
        if not isinstance(answer, str) or not answer.strip():
            raise ValidationError(f"FAQ entry {index} has no answer.")
        if len(question) > FAQ_QUESTION_MAX or len(answer) > FAQ_ANSWER_MAX:
            raise ValidationError(f"FAQ entry {index} is too long.")


class SEOPage(TimeStampedModel):
    path = models.CharField(max_length=255, unique=True, validators=[validate_url_path])
    title = models.CharField(max_length=70)
    meta_description = models.CharField(max_length=160, blank=True)
    canonical_url = models.URLField(max_length=500, blank=True)
    noindex = models.BooleanField(default=False)

    class Meta:
        ordering = ["path"]

    def __str__(self) -> str:
        return self.path


class Redirect(TimeStampedModel):
    class StatusCode(models.IntegerChoices):
        MOVED_PERMANENTLY = 301, "301 Moved permanently"
        FOUND = 302, "302 Found"
        TEMPORARY = 307, "307 Temporary redirect"
        PERMANENT = 308, "308 Permanent redirect"

    source_path = models.CharField(max_length=255, unique=True, validators=[validate_url_path])
    target_path = models.CharField(max_length=255, validators=[validate_url_path])
    status_code = models.PositiveSmallIntegerField(
        choices=StatusCode.choices, default=StatusCode.MOVED_PERMANENTLY
    )
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ["source_path"]
        constraints = [
            models.CheckConstraint(
                condition=~Q(source_path=F("target_path")),
                name="redirect_not_self",
            ),
        ]

    def __str__(self) -> str:
        return f"{self.source_path} -> {self.target_path}"


class RolePage(TimeStampedModel):
    """FR-701: a public role checker page. Each page has its own title, description, H1 and FAQ."""

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        PUBLISHED = "published", "Published"

    slug = models.SlugField(max_length=120, unique=True, validators=[validate_slug_format])
    path = models.CharField(max_length=255, unique=True, validators=[validate_url_path])
    role_name = models.CharField(max_length=120)
    title = models.CharField(max_length=70, unique=True)
    h1 = models.CharField(max_length=120)
    meta_description = models.CharField(max_length=160)
    intro = models.TextField(max_length=2000, blank=True)
    faq = models.JSONField(default=list, blank=True, validators=[validate_faq])
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.DRAFT)
    published_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["role_name"]
        constraints = [
            models.CheckConstraint(
                condition=Q(status="draft") | Q(published_at__isnull=False),
                name="published_role_pages_have_date",
            ),
        ]

    def __str__(self) -> str:
        return self.title

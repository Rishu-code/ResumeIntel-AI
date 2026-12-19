from __future__ import annotations

from django.db import models
from django.db.models import F, Q

from core.models import TimeStampedModel
from core.validators import validate_url_path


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

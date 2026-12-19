"""Abstract base models shared by every domain app."""

from __future__ import annotations

import uuid

from django.db import models


class UUIDModel(models.Model):
    """Primary key is a UUID so identifiers are not enumerable."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True


class TimeStampedModel(UUIDModel):
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class AppendOnlyMixin:
    """Blocks updates to rows that must not change after creation (versions, audit entries)."""

    def save(self, *args: object, **kwargs: object) -> None:
        if not self._state.adding:
            raise RuntimeError(f"{type(self).__name__} rows are append-only and cannot be updated.")
        super().save(*args, **kwargs)  # type: ignore[misc]

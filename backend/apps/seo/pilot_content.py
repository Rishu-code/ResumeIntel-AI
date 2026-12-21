"""Loads the pilot role page content (FR-701) as drafts. Staff review and publish in the admin.

Nothing here publishes a page. A page that is already published is never overwritten.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.seo.models import RolePage

CONTENT_PATH = Path(__file__).parent / "content" / "pilot_role_pages.json"
FIELDS = ("slug", "path", "role_name", "title", "h1", "meta_description", "intro", "faq")


@dataclass
class LoadResult:
    created: list[str]
    updated: list[str]
    skipped_published: list[str]


def read_content(path: Path = CONTENT_PATH) -> list[dict[str, Any]]:
    items = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(items, list):
        raise ValidationError("Pilot content must be a list of pages.")
    return items


@transaction.atomic
def load_pilot_pages(items: list[dict[str, Any]] | None = None) -> LoadResult:
    result = LoadResult(created=[], updated=[], skipped_published=[])
    for item in items if items is not None else read_content():
        values = {key: item[key] for key in FIELDS}
        existing = RolePage.objects.filter(slug=values["slug"]).first()
        if existing is not None and existing.status == RolePage.Status.PUBLISHED:
            result.skipped_published.append(values["slug"])
            continue
        page = existing or RolePage(status=RolePage.Status.DRAFT)
        for key, value in values.items():
            setattr(page, key, value)
        page.status = RolePage.Status.DRAFT
        page.published_at = None
        page.full_clean()  # same validation the admin applies
        page.save()
        (result.updated if existing is not None else result.created).append(values["slug"])
    return result

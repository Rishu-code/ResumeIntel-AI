"""FR-904 link check: a learning link is shown only after a live request confirms it.

Rules:
- Only https URLs are fetched. Anything else is marked broken without a request.
- 2xx and 3xx answers mark the link verified. Other HTTP answers mark it broken.
- A network error (timeout, DNS, refused) leaves it unverified, so an outage on our side does
  not look like a broken resource, and an unverified link is not shown in roadmaps.
"""

from __future__ import annotations

import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from django.utils import timezone

from apps.career.models import LearningResource

TIMEOUT_SECONDS = 10
USER_AGENT = "ResumeIntel-LinkCheck/1.0"

Fetch = Callable[[str], int]


def default_fetch(url: str) -> int:
    if not url.startswith("https://"):
        raise ValueError("Only https links are fetched.")
    request = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})  # noqa: S310
    try:
        # The scheme is checked above, so only https URLs reach urlopen.
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            return int(response.status)
    except urllib.error.HTTPError as exc:
        return exc.code


def check_one(resource: LearningResource, fetch: Fetch = default_fetch) -> str:
    """Updates one resource from a live check and returns its new status."""
    now = timezone.now()
    if not resource.url.startswith("https://"):
        resource.status = LearningResource.Status.BROKEN
        resource.http_status = None
        resource.last_checked_at = now
        resource.save(update_fields=["status", "http_status", "last_checked_at", "updated_at"])
        return resource.status
    try:
        code = fetch(resource.url)
    except (OSError, ValueError):
        # Network trouble on our side: keep the link out of roadmaps until a check succeeds.
        resource.status = LearningResource.Status.UNVERIFIED
        resource.http_status = None
        resource.last_checked_at = now
    else:
        resource.status = (
            LearningResource.Status.VERIFIED
            if 200 <= code < 400
            else LearningResource.Status.BROKEN
        )
        resource.http_status = code
        resource.last_checked_at = now
    resource.save(update_fields=["status", "http_status", "last_checked_at", "updated_at"])
    return resource.status


def check_all(fetch: Fetch = default_fetch) -> dict[str, Any]:
    counts = {"checked": 0, LearningResource.Status.VERIFIED: 0, LearningResource.Status.BROKEN: 0}
    counts[LearningResource.Status.UNVERIFIED] = 0
    for resource in LearningResource.objects.all():
        status = check_one(resource, fetch)
        counts["checked"] += 1
        counts[status] += 1
    return counts

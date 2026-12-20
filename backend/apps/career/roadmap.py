"""FR-904 roadmap generation from a job match.

Steps come from the matcher's missing required skills first, then missing preferred skills.
Resources are only attached when they are verified. The text never claims the user has a skill.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction
from django.db.models import Max

from apps.career.models import CareerRoadmap, LearningResource, RoadmapMilestone
from apps.skills.models import Skill

MAX_STEPS = 12
TITLE_PREFIX = "Close the gap: "


def gap_names(result: dict[str, Any]) -> list[str]:
    names: list[str] = []
    seen: set[str] = set()
    for key in ("missing_required_skills", "missing_preferred_skills"):
        for raw in result.get(key, []) or []:
            name = str(raw).strip()
            if name and name.lower() not in seen:
                seen.add(name.lower())
                names.append(name)
    return names[:MAX_STEPS]


def _description(name: str, resource: LearningResource | None) -> str:
    caveat = f"Add {name} to your resume only if you have real experience with it."
    if resource is None:
        return f"No verified learning resource yet. {caveat}"
    return f"Start with {resource.title} ({resource.provider}). {caveat}"


def generate_steps(roadmap: CareerRoadmap, match_result: dict[str, Any]) -> dict[str, int]:
    """Adds one milestone per gap. Gaps that already have a milestone are skipped, so a repeat
    call adds nothing new."""
    created = skipped = 0
    with transaction.atomic():
        CareerRoadmap.objects.select_for_update().get(pk=roadmap.pk)
        existing = set(
            RoadmapMilestone.objects.filter(roadmap=roadmap).values_list("title", flat=True)
        )
        last = RoadmapMilestone.objects.filter(roadmap=roadmap).aggregate(last=Max("position"))
        position = (last["last"] or 0) + 1
        for name in gap_names(match_result):
            title = f"{TITLE_PREFIX}{name}"[:200]
            if title in existing:
                skipped += 1
                continue
            skill = Skill.objects.filter(name__iexact=name).first()
            resource = None
            if skill is not None:
                resource = (
                    LearningResource.objects.filter(
                        skill=skill, status=LearningResource.Status.VERIFIED
                    )
                    .order_by("title")
                    .first()
                )
            RoadmapMilestone.objects.create(
                roadmap=roadmap,
                title=title,
                description=_description(name, resource),
                position=position,
                skill=skill,
                resource=resource,
            )
            position += 1
            created += 1
    return {"created": created, "skipped": skipped}

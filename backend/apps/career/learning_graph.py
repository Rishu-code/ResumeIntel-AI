"""Skill dependency graph and gap analysis (Phase 17).

Everything here is deterministic and reviewable. PREREQUISITES is a curated list of which skills
usually come first. It is a planning aid, not a claim about any person or any course.
"""

from __future__ import annotations

import heapq
from typing import Any

from apps.jobs.matching.taxonomy import normalise_skill, related_skills

# skill -> skills to learn before it (canonical names from the taxonomy). Reviewed by hand.
PREREQUISITES: dict[str, tuple[str, ...]] = {
    "django": ("python",),
    "django rest framework": ("django", "rest api"),
    "fastapi": ("python",),
    "flask": ("python",),
    "pytest": ("python",),
    "pandas": ("python",),
    "numpy": ("python",),
    "scikit-learn": ("python", "numpy", "pandas"),
    "pytorch": ("python",),
    "tensorflow": ("python",),
    "machine learning": ("python", "pandas"),
    "deep learning": ("machine learning",),
    "natural language processing": ("machine learning",),
    "large language models": ("machine learning", "python"),
    "retrieval augmented generation": ("large language models",),
    "langchain": ("large language models", "python"),
    "celery": ("python", "redis"),
    "postgresql": ("sql",),
    "docker": ("linux",),
    "kubernetes": ("docker",),
    "ci/cd": ("git",),
    "react": ("javascript",),
    "typescript": ("javascript",),
    "next.js": ("react", "javascript"),
    "node.js": ("javascript",),
}

REQUIRED_PRIORITY = 3
PREREQUISITE_PRIORITY = 2
PREFERRED_PRIORITY = 1

# Matcher evidence status -> how strongly the resume already shows the skill (0 to 1).
EVIDENCE_LEVEL = {"met": 1.0, "transferable": 0.5, "uncertain": 0.25, "missing": 0.0}


class GraphError(ValueError):
    pass


def canonical(name: str) -> str:
    """Taxonomy name when the skill is known, otherwise the lower-cased text."""
    return normalise_skill(name) or name.strip().lower()


def prerequisites_of(skill: str) -> tuple[str, ...]:
    return PREREQUISITES.get(skill, ())


def gap_lists(result: dict[str, Any]) -> dict[str, list[str]]:
    """Split the matcher result into the analysis categories the spec asks for."""
    matched = sorted({canonical(s) for s in result.get("matched_skills", []) or []})
    required = sorted({canonical(s) for s in result.get("missing_required_skills", []) or []})
    preferred = sorted({canonical(s) for s in result.get("missing_preferred_skills", []) or []})
    transferable = sorted(
        {canonical(row["skill"]) for row in result.get("transferable_skills", []) or []}
    )
    uncertain = sorted(
        {
            canonical(row["requirement"])
            for row in result.get("evidence_matrix", []) or []
            if row.get("status") == "uncertain" and row.get("requirement")
        }
    )
    return {
        "existing": matched,
        "missing_mandatory": required,
        "missing_preferred": preferred,
        "transferable": transferable,
        "needs_improvement": uncertain,
    }


def analyse(result: dict[str, Any], existing_skills: list[str]) -> dict[str, Any]:
    """Gap analysis plus the skills that are supporting (prerequisites the user has not got yet)."""
    lists = gap_lists(result)
    have = set(lists["existing"]) | {canonical(s) for s in existing_skills if s.strip()}
    gaps = set(lists["missing_mandatory"]) | set(lists["missing_preferred"])
    supporting: set[str] = set()
    for skill in gaps:
        for pre in prerequisites_of(skill):
            if pre not in have and pre not in gaps:
                supporting.add(pre)
    return {
        "existing_skills": sorted(have),
        "missing_mandatory_skills": lists["missing_mandatory"],
        "missing_preferred_skills": lists["missing_preferred"],
        "transferable_skills": lists["transferable"],
        "skills_requiring_improvement": lists["needs_improvement"],
        "supporting_skills": sorted(supporting),
        "transferable_via": {
            canonical(row["skill"]): sorted(related_skills(canonical(row["skill"])) & have)
            for row in result.get("transferable_skills", []) or []
        },
    }


def radar(result: dict[str, Any], existing_skills: list[str]) -> list[dict[str, Any]]:
    """One point per skill the matcher judged, with a 0 to 1 level from the evidence status."""
    points: dict[str, float] = {}
    for row in result.get("evidence_matrix", []) or []:
        if not row.get("requirement"):
            continue
        level = EVIDENCE_LEVEL.get(str(row.get("status")), 0.0)
        name = canonical(str(row["requirement"]))
        points[name] = max(points.get(name, 0.0), level)
    for name in existing_skills:
        points[canonical(name)] = max(points.get(canonical(name), 0.0), 1.0)
    return [{"skill": name, "level": level} for name, level in sorted(points.items())]


def learning_order(targets: dict[str, int], have: set[str]) -> list[dict[str, Any]]:
    """Skills to learn in dependency order. Prerequisites come first. Ties go to higher priority.

    `targets` maps each skill to its priority. Prerequisites the user already has are skipped.
    Raises GraphError on a cycle so a bad edit to PREREQUISITES cannot pass silently.
    """
    needed: dict[str, int] = dict(targets)
    queue = list(targets)
    while queue:
        skill = queue.pop()
        for pre in prerequisites_of(skill):
            if pre in have:
                continue
            if pre not in needed:
                needed[pre] = PREREQUISITE_PRIORITY
                queue.append(pre)
            else:
                needed[pre] = max(needed[pre], PREREQUISITE_PRIORITY)

    indegree = {s: 0 for s in needed}
    dependants: dict[str, list[str]] = {s: [] for s in needed}
    for skill in needed:
        for pre in prerequisites_of(skill):
            if pre in needed:
                indegree[skill] += 1
                dependants[pre].append(skill)

    ready = [(-needed[s], s) for s in needed if indegree[s] == 0]
    heapq.heapify(ready)
    order: list[dict[str, Any]] = []
    while ready:
        _, skill = heapq.heappop(ready)
        order.append({"skill": skill, "priority": needed[skill]})
        for nxt in dependants[skill]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                heapq.heappush(ready, (-needed[nxt], nxt))
    if len(order) != len(needed):
        raise GraphError("The skill prerequisites contain a cycle.")
    return order

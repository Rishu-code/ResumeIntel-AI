"""FR-602 Career Improvement Loop.

A cycle is one scored snapshot of a newer resume version. Progress is only summarised after
PROGRESS_CYCLES cycles, so early numbers are not read as a trend.
"""

from __future__ import annotations

from typing import Any

from django.db import transaction

from apps.analysis.scoring.model import CATEGORIES
from apps.analysis.services import score_resume_version
from apps.career.errors import CareerError
from apps.career.models import ImprovementCycle, ImprovementGoal
from apps.jobs.services import run_job_match

PROGRESS_CYCLES = 3


def record_cycle(goal: ImprovementGoal, resume_version: Any) -> ImprovementCycle:
    if resume_version.resume_id != goal.resume_id:
        raise CareerError(
            "version_not_for_goal", 400, "That version belongs to a different resume."
        )
    with transaction.atomic():
        ImprovementGoal.objects.select_for_update().get(pk=goal.pk)
        last = goal.cycles.order_by("-position").first()
        if last is not None and resume_version.version_number <= last.resume_version.version_number:
            raise CareerError(
                "version_not_newer",
                400,
                "Record a newer version of the resume. Each cycle needs changes to score.",
            )
        report = score_resume_version(resume_version)
        match_score = None
        if goal.job_id is not None:
            match = run_job_match(owner=goal.owner, job=goal.job, resume_version=resume_version)
            match_score = match.score
        return ImprovementCycle.objects.create(
            goal=goal,
            position=(last.position + 1) if last else 1,
            resume_version=resume_version,
            overall_score=report.overall,
            match_score=match_score,
            category_scores={
                name: (None if cat.score is None else round(cat.score, 1))
                for name, cat in report.categories.items()
            },
        )


def progress(goal: ImprovementGoal) -> dict[str, Any]:
    cycles = list(goal.cycles.select_related("resume_version").order_by("position"))
    body: dict[str, Any] = {
        "goal_id": str(goal.pk),
        "target_score": goal.target_score,
        "cycles_recorded": len(cycles),
        "cycles_needed": PROGRESS_CYCLES,
        "cycles": [
            {
                "position": c.position,
                "version_id": str(c.resume_version_id),
                "version_number": c.resume_version.version_number,
                "overall_score": c.overall_score,
                "match_score": c.match_score,
            }
            for c in cycles
        ],
    }
    if len(cycles) < PROGRESS_CYCLES:
        return {**body, "status": "in_progress", "summary": None}

    first, latest = cycles[0], cycles[-1]
    ordered = [c for c in CATEGORIES if c in first.category_scores or c in latest.category_scores]
    categories = []
    for name in ordered:
        before = first.category_scores.get(name)
        after = latest.category_scores.get(name)
        change = None if before is None or after is None else round(after - before, 1)
        categories.append({"category": name, "before": before, "after": after, "change": change})

    reached = goal.target_score is not None and latest.overall_score >= goal.target_score
    scored = [(name, s) for name, s in latest.category_scores.items() if s is not None]
    if reached:
        next_action = "Target reached. Keep the latest version, or raise the target."
    elif scored:
        weakest, value = min(scored, key=lambda item: item[1])
        next_action = f"Improve {weakest} next. It is your lowest category at {value}."
    else:
        next_action = "Add evidence to the resume so each category can be scored."

    return {
        **body,
        "status": "target_reached" if reached else "in_progress",
        "summary": {
            "overall_before": first.overall_score,
            "overall_after": latest.overall_score,
            "overall_change": latest.overall_score - first.overall_score,
            "categories": categories,
            "compared_versions": [str(first.resume_version_id), str(latest.resume_version_id)],
            "next_action": next_action,
        },
    }

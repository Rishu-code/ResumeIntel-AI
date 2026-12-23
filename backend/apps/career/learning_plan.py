"""Personalised learning plan (Phase 17): weekly objectives for 30, 60, 90 or 180 days.

Hours are fixed-rule estimates from the skill's priority and the user's experience level. They are
never presented as measured times. Resources come only from the verified list the caller passes
in. No course, certification or link is generated here.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from apps.career.learning_graph import (
    PREFERRED_PRIORITY,
    PREREQUISITE_PRIORITY,
    REQUIRED_PRIORITY,
    prerequisites_of,
)

DURATIONS = (30, 60, 90, 180)
EXPERIENCE_LEVELS = ("student", "junior", "mid", "senior")
LEARNING_STYLES = ("reading", "video", "hands_on", "project")

# Experienced people usually need less time for the same skill. These factors are estimates.
LEVEL_FACTOR = {"student": 1.3, "junior": 1.0, "mid": 0.8, "senior": 0.6}
BASE_HOURS = {
    REQUIRED_PRIORITY: 12,
    PREFERRED_PRIORITY: 8,
    PREREQUISITE_PRIORITY: 6,
}
EXERCISES_BY_STYLE = {"reading": 1, "video": 1, "hands_on": 2, "project": 2}
CHECKPOINT_EVERY_WEEKS = 4
ESTIMATE_NOTE = (
    "Hours and weeks are estimates from fixed rules. They are not measured times, and real "
    "study time varies."
)


@dataclass(frozen=True)
class PlanConfig:
    duration_days: int
    study_hours_per_week: int
    experience_level: str
    learning_style: str

    def __post_init__(self) -> None:
        if self.duration_days not in DURATIONS:
            raise ValueError("duration_days must be one of 30, 60, 90 or 180.")
        if not 1 <= self.study_hours_per_week <= 40:
            raise ValueError("study_hours_per_week must be between 1 and 40.")
        if self.experience_level not in EXPERIENCE_LEVELS:
            raise ValueError("experience_level is not recognised.")
        if self.learning_style not in LEARNING_STYLES:
            raise ValueError("learning_style is not recognised.")

    @property
    def weeks(self) -> int:
        return math.ceil(self.duration_days / 7)


def estimated_hours(priority: int, experience_level: str) -> int:
    base = BASE_HOURS.get(priority, BASE_HOURS[PREREQUISITE_PRIORITY])
    return max(1, round(base * LEVEL_FACTOR[experience_level]))


def _exercises(skill: str, style: str) -> list[str]:
    count = EXERCISES_BY_STYLE[style]
    return [
        f"Exercise {n}: write a small program or script that uses {skill}, and keep it in a "
        "public repository."
        for n in range(1, count + 1)
    ]


def build_plan(
    order: list[dict[str, Any]],
    have: set[str],
    config: PlanConfig,
    resources: Callable[[str], list[str]],
    projects: list[dict[str, Any]],
) -> dict[str, Any]:
    """Allocate learning in dependency order across the weeks, within the weekly hour budget."""
    queue = [
        {
            "skill": item["skill"],
            "priority": item["priority"],
            "hours_left": estimated_hours(item["priority"], config.experience_level),
        }
        for item in order
    ]
    finished: set[str] = set(have)
    attached_projects: set[str] = set()
    weeks: list[dict[str, Any]] = []

    for week_no in range(1, config.weeks + 1):
        budget = config.study_hours_per_week
        items: list[dict[str, Any]] = []
        milestones: list[str] = []
        while budget > 0 and queue:
            head = queue[0]
            take = min(budget, head["hours_left"])
            skill = head["skill"]
            budget -= take
            head["hours_left"] -= take
            items.append(_item(skill, head["priority"], take, config, finished, resources))
            if head["hours_left"] == 0:
                queue.pop(0)
                finished.add(skill)
                milestones.append(f"Finished {skill}")
        week_projects = []
        for project in projects:
            # A project attaches only when every skill it needs is held or finished in this plan.
            if (
                project["id"] in attached_projects
                or not set(project["required_skills"]) <= finished
            ):
                continue
            attached_projects.add(project["id"])
            week_projects.append({"id": project["id"], "title": project["title"]})
        if week_no % CHECKPOINT_EVERY_WEEKS == 0 or (not queue and items):
            milestones.append(f"Checkpoint at week {week_no}: review progress and update evidence")
        weeks.append(
            {
                "week": week_no,
                "estimated_hours": config.study_hours_per_week - budget,
                "objective": _objective(items),
                "learning_items": items,
                "portfolio_projects": week_projects,
                "milestones": milestones,
            }
        )

    beyond = [
        {"skill": item["skill"], "estimated_hours_left": item["hours_left"]} for item in queue
    ]
    return {
        "duration_days": config.duration_days,
        "weeks": weeks,
        "beyond_plan": beyond,
        "unattached_projects": [
            {"id": p["id"], "title": p["title"]}
            for p in projects
            if p["id"] not in attached_projects
        ],
        "estimate_note": ESTIMATE_NOTE,
    }


def _item(
    skill: str,
    priority: int,
    hours: int,
    config: PlanConfig,
    finished: set[str],
    resources: Callable[[str], list[str]],
) -> dict[str, Any]:
    pres = [
        {"skill": pre, "status": "already_have" if pre in finished else "learn_first"}
        for pre in prerequisites_of(skill)
    ]
    verified = resources(skill)
    return {
        "skill": skill,
        "kind": _kind(priority),
        "estimated_hours": hours,
        "prerequisites": pres,
        "learning_resources": verified,
        "resources_note": None if verified else "No verified learning resource yet.",
        "exercises": _exercises(skill, config.learning_style),
        "assessment": f"Self-check: explain {skill} in your own words, then build the exercise "
        "without notes.",
        "interview_prep": f"Be ready to say how you have used {skill}. If you have not used it "
        "yet, say you are learning it and describe the exercise you did.",
    }


def _kind(priority: int) -> str:
    if priority == REQUIRED_PRIORITY:
        return "required"
    if priority == PREFERRED_PRIORITY:
        return "preferred"
    return "prerequisite"


def _objective(items: list[dict[str, Any]]) -> str:
    if not items:
        return "No planned learning this week; the time budget was used up earlier."
    names = ", ".join(item["skill"] for item in items)
    return f"Learn and practise {names}."

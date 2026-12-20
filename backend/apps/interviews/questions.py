"""Question plans for a mock interview. Every question is built from the job text, the user's
own resume lines, or a fixed behavioural bank. Nothing is invented about the person."""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.jobs.matching.job_profile import extract_profile

MIN_COUNT = 1
MAX_COUNT = 12
DEFAULT_COUNT = 8

BEHAVIOURAL = (
    "Tell me about a time you had to learn a tool or skill quickly. What did you do, and what "
    "was the result?",
    "Describe a disagreement with a colleague about a technical decision. How did you resolve it?",
    "Tell me about a project that did not go as planned. What would you change now?",
    "Describe a mistake you made at work. How did you handle it and what did you learn?",
)


def _resume_points(resume_text: str | None, limit: int = 2) -> list[str]:
    if not resume_text:
        return []
    points: list[str] = []
    for line in resume_text.splitlines():
        if BULLET_MARKER.match(line):
            cleaned = re.sub(r"\s+", " ", BULLET_MARKER.sub("", line, count=1)).strip()
            if cleaned:
                points.append(cleaned[:160])
        if len(points) == limit:
            break
    return points


def build_plan(
    *,
    role_title: str,
    job_title: str | None = None,
    job_raw_text: str | None = None,
    resume_text: str | None = None,
    count: int = DEFAULT_COUNT,
) -> list[tuple[str, str]]:
    """Returns (category, text) pairs in interview order, at most `count` long."""
    if not MIN_COUNT <= count <= MAX_COUNT:
        raise ValueError("count out of range")
    plan: list[tuple[str, str]] = [
        ("motivation", f"Why are you interested in the {role_title} role?")
    ]
    required: list[str] = []
    preferred: list[str] = []
    min_years: int | None = None
    if job_raw_text:
        profile = extract_profile(job_title or role_title, job_raw_text)
        required = _unique(_display(item.text, job_raw_text) for item in profile.required_skills)
        preferred = _unique(_display(item.text, job_raw_text) for item in profile.preferred_skills)
        min_years = profile.min_years

    def skill_question(name: str) -> tuple[str, str]:
        return (
            "skill",
            f"How have you used {name} in practice? Describe the context, your part, and the "
            "outcome.",
        )

    # Interleaved so a short interview still covers the job, the resume and behaviour.
    plan.extend(skill_question(name) for name in required[:2])
    plan.extend(
        (
            "resume",
            f'Walk me through this point on your resume: "{point}". What was your role, '
            "and what changed?",
        )
        for point in _resume_points(resume_text)
    )
    if min_years:
        plan.append(
            (
                "experience",
                f"This role asks for {min_years}+ years of experience. Walk me through the "
                "experience you consider most relevant.",
            )
        )
    plan.extend(skill_question(name) for name in required[2:4])
    plan.extend(
        ("skill", f"How would you approach learning {name} for this role?")
        for name in preferred[:1]
    )
    plan.extend(("behavioural", text) for text in BEHAVIOURAL)
    return plan[:count]


def _unique(names: Any) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for name in names:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            out.append(name)
    return out


def _display(name: str, raw_text: str) -> str:
    """Shows a skill with the casing the job text uses, so questions read naturally."""
    match = re.search(re.escape(name), raw_text, re.IGNORECASE)
    return match.group(0) if match else name

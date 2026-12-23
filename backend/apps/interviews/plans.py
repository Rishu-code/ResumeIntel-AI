"""Question plans for the practice interview types (Phase 18).

Every question comes from one of four sources: the job description (skills and
responsibilities, with the line they came from), the user's resume (bullets and projects), the
Digital Twin's sourced project lines, or a fixed bank. Nothing about the person is invented.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.analysis.twin import build_twin
from apps.interviews.questions import BEHAVIOURAL, _display, _resume_points, _unique
from apps.jobs.matching.job_profile import extract_profile

QUESTION_COUNT = {"easy": 5, "medium": 7, "hard": 9}
TIME_LIMIT_SECONDS = {"easy": 180, "medium": 120, "hard": 90}
FOLLOW_UPS_ALLOWED = {"easy": False, "medium": True, "hard": True}
MAX_QUESTIONS = 16  # main questions plus follow-ups

MOTIVATION = "Why are you interested in the {role} role?"
GENERIC_BANK = (
    "How do you decide what to work on first when several tasks compete?",
    "Describe feedback you received that changed how you work.",
)
HR_BANK = (
    "What are your strengths for this role, and where have you seen them used?",
    "What are you looking for in your next role?",
    "How do you prefer to work with others on a team, and why?",
)
TECHNICAL_TRADE_OFF = (
    "Describe a technical decision you made that involved a trade-off. What did you choose, and "
    "what would you do differently now?"
)
PROJECT_HARDEST = "Which part of this project was the hardest, and how did you handle it?"
PROJECT_CHANGE = "If you rebuilt this project today, what would you change, and why?"
FRESHER_LEARNING = "How would you approach learning {skill} for this role?"
SKILL_PRACTICE = (
    "How have you used {skill} in practice? Describe the context, your part, and the outcome."
)
SKILL_DESIGN = (
    "Walk me through how you would design or debug a problem that involves {skill}. "
    "What trade-offs would you consider?"
)
YEARS = (
    "This role asks for {years}+ years of experience. Walk me through the experience you consider "
    "most relevant."
)


@dataclass(frozen=True)
class PlannedQuestion:
    category: str
    text: str
    skill: str = ""


def _items(lines: list[dict[str, Any]], limit: int) -> list[str]:
    return [str(item["text"])[:160] for item in lines[:limit]]


def build_conversation_plan(
    *,
    interview_type: str,
    difficulty: str,
    role_title: str,
    job_title: str | None = None,
    job_raw_text: str | None = None,
    resume_text: str | None = None,
) -> list[PlannedQuestion]:
    if difficulty not in QUESTION_COUNT:
        raise ValueError("unknown difficulty")
    count = QUESTION_COUNT[difficulty]

    required: list[tuple[str, int]] = []
    preferred: list[str] = []
    responsibilities: list[str] = []
    min_years: int | None = None
    if job_raw_text:
        profile = extract_profile(job_title or role_title, job_raw_text)
        required = [
            (_display(s.text, job_raw_text), s.source_line) for s in profile.required_skills
        ]
        required = [(name, line) for name, line in _dedupe_pairs(required)]
        preferred = _unique(_display(s.text, job_raw_text) for s in profile.preferred_skills)
        responsibilities = [s.text[:160] for s in profile.responsibilities]
        min_years = profile.min_years

    twin_projects: list[str] = []
    if resume_text:
        twin_projects = _items(build_twin(resume_text)["projects"], 3)
    resume_points = _resume_points(resume_text, limit=3)
    skill_names = [name for name, _ in required]

    def skills(names: list[str], template: str) -> list[PlannedQuestion]:
        return [
            PlannedQuestion("skill", template.format(skill=name), skill=name.lower())
            for name in names
        ]

    def projects() -> list[PlannedQuestion]:
        out = [
            PlannedQuestion(
                "project",
                f'Take me through this project from your resume: "{text}". What did you decide, '
                "and why?",
            )
            for text in twin_projects
        ]
        out.append(PlannedQuestion("project", PROJECT_HARDEST))
        out.append(PlannedQuestion("project", PROJECT_CHANGE))
        return out

    def resume() -> list[PlannedQuestion]:
        return [
            PlannedQuestion(
                "resume",
                f'Walk me through this point on your resume: "{point}". What was your role, and '
                "what changed?",
            )
            for point in resume_points
        ]

    def experience() -> list[PlannedQuestion]:
        return [PlannedQuestion("experience", YEARS.format(years=min_years))] if min_years else []

    def responsibility() -> list[PlannedQuestion]:
        return [
            PlannedQuestion(
                "responsibility",
                f'The role includes this responsibility: "{text}". How would you approach it?',
            )
            for text in responsibilities[:2]
        ]

    motivation = [PlannedQuestion("motivation", MOTIVATION.format(role=role_title))]
    behavioural = [PlannedQuestion("behavioural", text) for text in BEHAVIOURAL]
    hr = [PlannedQuestion("hr", text) for text in HR_BANK]

    if interview_type == "hr":
        parts = motivation + hr[:2] + resume() + behavioural[:1] + hr[2:]
    elif interview_type == "technical":
        parts = [
            *skills(skill_names[:4], SKILL_DESIGN),
            PlannedQuestion("technical", TECHNICAL_TRADE_OFF),
            *resume()[:1],
            *experience(),
            *skills(preferred[:1], FRESHER_LEARNING),
        ]
    elif interview_type == "behavioral":
        parts = (
            behavioural[:3]
            + resume()[:2]
            + skills(skill_names[:1], SKILL_PRACTICE)
            + behavioural[3:]
        )
    elif interview_type == "project":
        parts = projects() + resume()[:1] + behavioural[:1]
    elif interview_type == "fresher":
        parts = (
            motivation
            + projects()[:3]
            + skills(skill_names[:2], FRESHER_LEARNING)
            + behavioural[:2]
            + resume()[:1]
            + behavioural[2:]
        )
    elif interview_type == "role_specific":
        parts = (
            motivation
            + skills(skill_names[:3], SKILL_PRACTICE)
            + responsibility()
            + experience()
            + resume()[:1]
            + behavioural[:1]
        )
    else:
        raise ValueError("unknown interview type")

    # Fill with the general banks if the source material was short, then drop duplicates.
    generic = [PlannedQuestion("general", text) for text in GENERIC_BANK]
    filler = motivation + behavioural + hr + generic
    seen: set[str] = set()
    plan: list[PlannedQuestion] = []
    for item in parts + filler:
        if item.text not in seen:
            seen.add(item.text)
            plan.append(item)
    return plan[:count]


def _dedupe_pairs(pairs: list[tuple[str, int]]) -> list[tuple[str, int]]:
    seen: set[str] = set()
    out: list[tuple[str, int]] = []
    for name, line in pairs:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            out.append((name, line))
    return out

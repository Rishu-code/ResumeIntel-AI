"""AI recruiter simulation (RECRUITER_VERSION 1.0.0).

Five simulated viewpoints read one resume, optionally against one job. Every point of feedback
comes from fixed rules on the text and the job: line counts, metric and timeframe checks from the
evidence checker, the skill matcher, and fixed wording. No model is used. Nothing is inferred
about the person.

This is an AI simulation for practice. It is not a hiring decision, and no real recruiter has
read the resume. The simulation never produces an overall score or a hire/no-hire result.
Name, age, gender, photo, nationality, marital status and other personal characteristics are not
read, scored, or repeated in the feedback.
"""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.evidence import evaluate_bullet
from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.analysis.twin import build_twin
from apps.jobs.matching.matcher import extract_resume_facts, match_text

RECRUITER_VERSION = "1.0.0"
DISCLAIMER = (
    "AI simulation for practice. This is not an actual hiring decision, and no recruiter or "
    "employer has reviewed this resume. Nothing here predicts whether you will be hired."
)
STRONG_AT = 0.7
CONCERN_BELOW = 0.5
OWNERSHIP_VERBS = frozenset(
    "led built owned launched shipped designed created drove delivered implemented developed "
    "managed improved reduced automated migrated architected maintained wrote ran set".split()
)

MODES: dict[str, dict[str, Any]] = {
    "hr": {
        "label": "HR recruiter",
        "first_look": "An HR recruiter first checks whether the resume is easy to read and whether "
        "the experience is laid out in a clear order.",
        "priority": ("structure", "length_fit", "metrics"),
        "questions": (
            "What are you looking for in your next role?",
            "How do you prefer to work with others on a team?",
        ),
        "advice": ("Keep one consistent date and heading style so the history is easy to scan.",),
    },
    "technical": {
        "label": "Technical recruiter",
        "first_look": "A technical recruiter looks for named tools, the work done with them, and "
        "evidence of depth.",
        "priority": ("skills_match", "metrics", "length_fit"),
        "questions": (
            "Which of the skills in your resume have you used in production, and for how long?",
        ),
        "advice": ("Name the tools in the bullet where you used them, not only in a skills list.",),
    },
    "hiring_manager": {
        "label": "Hiring manager",
        "first_look": "A hiring manager asks what changed because of this person's work and "
        "whether it fits the team's needs.",
        "priority": ("metrics", "skills_match", "ownership"),
        "questions": ("What was the most important result you delivered in your last role?",),
        "advice": ("Lead each bullet with the result, then the action that produced it.",),
    },
    "startup": {
        "label": "Startup recruiter",
        "first_look": "A startup recruiter looks for ownership, breadth and things shipped end to "
        "end.",
        "priority": ("ownership", "metrics", "skills_match"),
        "questions": ("Describe something you shipped end to end without being asked.",),
        "advice": ("Start bullets with the action you took and the thing you delivered.",),
    },
    "enterprise": {
        "label": "Enterprise recruiter",
        "first_look": "An enterprise recruiter checks for structured sections, process and "
        "documented scope.",
        "priority": ("structure", "skills_match", "years_fit"),
        "questions": ("How do you document and hand over your work so others can maintain it?",),
        "advice": (
            "State the process, scale and any compliance work you did, where that is true.",
        ),
    },
}

SIGNAL_TEXT: dict[str, tuple[str, str]] = {
    "structure": (
        "Experience, skills and education sections are easy to find.",
        "Use clear section headings for experience, skills and education.",
    ),
    "length_fit": (
        "Most bullets are a readable length.",
        "Shorten or split bullets so each one makes a single point (about 8 to 30 words).",
    ),
    "metrics": (
        "Several bullets show a measurable result.",
        "Add a measurable result to bullets that describe outcomes, using figures you can verify.",
    ),
    "ownership": (
        "Several bullets start with a verb that shows ownership.",
        "Start more bullets with the action you took, such as built, led or shipped.",
    ),
    "skills_match": (
        "Most required skills for the job appear in the resume.",
        "Show evidence for the required skills in a bullet where you used them.",
    ),
    "years_fit": (
        "The years of experience stated match the job's requirement.",
        "State your years of experience clearly if the job asks for a number.",
    ),
    "page_length": (
        "The resume is a workable length.",
        "Keep the resume to a length you can justify for the role.",
    ),
}


def _bullets(text: str) -> list[tuple[int, str]]:
    out: list[tuple[int, str]] = []
    for number, line in enumerate(text.splitlines(), start=1):
        if BULLET_MARKER.match(line):
            cleaned = BULLET_MARKER.sub("", line, count=1).strip()
            if cleaned:
                out.append((number, cleaned))
    return out


def _share(flags: list[bool]) -> float | None:
    return round(sum(flags) / len(flags), 2) if flags else None


def compute_signals(
    resume_text: str,
    *,
    job_title: str | None = None,
    job_raw_text: str | None = None,
) -> tuple[dict[str, float | None], dict[str, Any]]:
    """Signals from 0 to 1, or None where they cannot be measured. Also returns the matcher
    result when a job is given, so the qualifications section can use it."""
    twin = build_twin(resume_text)
    bullets = _bullets(resume_text)
    words = len(resume_text.split())
    present = [bool(twin[k]) for k in ("roles", "skills", "education")]
    present.append(bool(twin["projects"] or twin["achievements"]))
    metrics = [("metric" in evaluate_bullet(text).present) for _n, text in bullets]
    signals: dict[str, float | None] = {
        "structure": _share(present),
        "length_fit": _share(_bullet_flags("length_fit", bullets, metrics) or []),
        "metrics": _share(metrics),
        "ownership": _share(_bullet_flags("ownership", bullets, metrics) or []),
        "page_length": 1.0 if 200 <= words <= 900 else 0.5,
        "skills_match": None,
        "years_fit": None,
    }
    match: dict[str, Any] = {}
    if job_raw_text:
        match = match_text(job_title or "", job_raw_text, resume_text)
        requirements = match["requirements"]
        required = requirements["required_skills"]
        if required:
            signals["skills_match"] = round(len(match["matched_skills"]) / len(required), 2)
        if requirements["min_years"]:
            claimed = extract_resume_facts(resume_text).years_claimed
            signals["years_fit"] = (
                1.0 if claimed is not None and claimed >= requirements["min_years"] else 0.0
            )
    return signals, match


def _lines_for(bullets: list[tuple[int, str]], flags: list[bool], want: bool) -> list[int]:
    return [n for (n, _t), flag in zip(bullets, flags, strict=True) if flag is want][:3]


def build_simulation(
    resume_text: str,
    *,
    mode: str,
    job_title: str | None = None,
    job_raw_text: str | None = None,
) -> dict[str, Any]:
    if mode not in MODES:
        raise ValueError("unknown recruiter mode")
    config = MODES[mode]
    signals, match = compute_signals(resume_text, job_title=job_title, job_raw_text=job_raw_text)
    bullets = _bullets(resume_text)
    metric_flags = [("metric" in evaluate_bullet(t).present) for _n, t in bullets]

    def ordered(keys: tuple[str, ...]) -> list[str]:
        rest = [k for k in SIGNAL_TEXT if k not in keys]
        return [k for k in (*keys, *rest) if signals.get(k) is not None]

    order = ordered(config["priority"])
    strengths = [
        {"text": SIGNAL_TEXT[k][0], "lines": _signal_lines(k, bullets, metric_flags, True)}
        for k in order
        if (signals[k] or 0) >= STRONG_AT
    ]
    concerns = [
        {"text": SIGNAL_TEXT[k][1], "lines": _signal_lines(k, bullets, metric_flags, False)}
        for k in order
        if (signals[k] or 0) < CONCERN_BELOW
    ]
    clarity_values = [
        v
        for v in (signals["structure"], signals["length_fit"], signals["page_length"])
        if v is not None
    ]
    clarity = sum(clarity_values) / len(clarity_values) if clarity_values else 0.0
    level = "clear" if clarity >= 0.75 else "mixed" if clarity >= 0.5 else "unclear"
    clarity_points = [
        "Sections are clear."
        if (signals["structure"] or 0) >= STRONG_AT
        else "Sections are unclear.",
        "Bullets are a readable length."
        if (signals["length_fit"] or 0) >= STRONG_AT
        else "Bullets vary in length.",
    ]

    qualifications: dict[str, Any] = {
        "job_used": bool(job_raw_text),
        "matched": [],
        "missing_required": [],
        "transferable": [],
        "note": "No job description was selected, so qualifications are not compared with a job.",
    }
    if match:
        qualifications.update(
            matched=match["matched_skills"],
            missing_required=match["missing_required_skills"],
            transferable=match["transferable_skills"],
            note="Compared with the job description you selected. Skills are matched by name.",
        )

    first = [config["first_look"]]
    first.append(
        "The resume shows clear sections."
        if (signals["structure"] or 0) >= STRONG_AT
        else "Some expected section headings are missing, so the layout is harder to scan."
    )
    if (signals["metrics"] or 0) < CONCERN_BELOW:
        first.append("Few bullets show a measurable result.")

    questions = _questions(mode, bullets, metric_flags, match)
    improvements = [SIGNAL_TEXT[k][1] for k in order if (signals[k] or 0) < CONCERN_BELOW]
    improvements.extend(config["advice"])

    return {
        "mode": mode,
        "mode_label": config["label"],
        "disclaimer": DISCLAIMER,
        "recruiter_version": RECRUITER_VERSION,
        "first_impression": first,
        "resume_clarity": {"level": level, "points": clarity_points},
        "relevant_qualifications": qualifications,
        "strengths": strengths,
        "potential_concerns": concerns,
        "interview_questions": questions,
        "recommended_improvements": improvements[:6],
        "signals": signals,
        "scope_note": "Signals are measurements of the text, not scores of the person.",
    }


def _bullet_flags(
    key: str, bullets: list[tuple[int, str]], metric_flags: list[bool]
) -> list[bool] | None:
    """Which bullets show a signal, one flag per bullet. None when the signal does not describe
    individual bullets (section headings, skills and years are not bullets)."""
    if key == "metrics":
        return metric_flags
    if key == "length_fit":
        return [8 <= len(text.split()) <= 30 for _n, text in bullets]
    if key == "ownership":
        return [
            bool(text.split()) and text.split()[0].lower().strip(".,:;") in OWNERSHIP_VERBS
            for _n, text in bullets
        ]
    return None


def _signal_lines(
    key: str, bullets: list[tuple[int, str]], metric_flags: list[bool], strength: bool
) -> list[int]:
    """Resume lines behind a strength (bullets that show the signal) or a concern (bullets that
    do not). Signals that are not about bullets return no lines rather than misleading ones."""
    flags = _bullet_flags(key, bullets, metric_flags)
    if flags is None:
        return []
    return _lines_for(bullets, flags, want=strength)


def _questions(
    mode: str,
    bullets: list[tuple[int, str]],
    metric_flags: list[bool],
    match: dict[str, Any],
) -> list[str]:
    questions: list[str] = []
    for skill in (match.get("missing_required_skills") or [])[:2]:
        questions.append(
            f"The job asks for {skill}. Where have you used it, and what did you deliver with it?"
        )
    for (_n, text), has_metric in zip(bullets, metric_flags, strict=True):
        if not has_metric and len(questions) < 4:
            snippet = re.sub(r"\s+", " ", text)[:80]
            questions.append(
                f'Your bullet "{snippet}" does not show a result. What changed because of it?'
            )
            break
    questions.extend(MODES[mode]["questions"])
    return questions[:6]

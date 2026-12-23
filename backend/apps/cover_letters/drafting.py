"""Grounded cover letter drafts (Phase 15, extended in Phase 19).

A draft uses only text the user already has:
- skills named in the job's requirements AND named in the resume text;
- verified achievements: resume bullets (or Digital Twin achievements) that carry a metric or an
  outcome, quoted unchanged. When none has one, resume bullets are quoted and the letter says so;
- the company name from the job record, and sentences from the company details the user typed,
  quoted unchanged and labelled as the user's own information;
- years of experience only when the resume states them.

Skills missing from the resume are reported as notes, not written into the letter. Every number in
the letter must appear in the resume, the job or the company text, or the draft is refused.
Regeneration rotates the wording (the variant), never the facts.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from django.db import transaction

from apps.analysis.evidence import evaluate_bullet
from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.analysis.twin import build_twin
from apps.cover_letters.errors import CoverLetterError
from apps.cover_letters.models import CoverLetter
from apps.jobs.matching.job_profile import extract_profile
from apps.jobs.matching.matcher import extract_resume_facts
from apps.jobs.matching.taxonomy import find_skills, normalise_skill
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record

MAX_BULLETS = 2
MAX_COMPANY_SENTENCES = 2
VARIANTS = 3
DRAFT_VERSION = "2.0.0"
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+")

T = CoverLetter.Tone
OPENINGS: dict[str, tuple[str, ...]] = {
    T.PROFESSIONAL: (
        "I am applying for the {role}{at}.",
        "I would like to be considered for the {role}{at}.",
        "I am writing to express my interest in the {role}{at}.",
    ),
    T.FORMAL: (
        "I am writing to apply for the {role}{at}.",
        "I write to submit my application for the {role}{at}.",
        "Please accept this letter as my application for the {role}{at}.",
    ),
    T.CONCISE: (
        "Applying for the {role}{at}.",
        "I would like to apply for the {role}{at}.",
        "I am applying for the {role}{at}, and my relevant experience is below.",
    ),
    T.ENTHUSIASTIC: (
        "I am excited to apply for the {role}{at}.",
        "I was glad to find the {role}{at}, and I would love to contribute.",
        "I am keen to bring my hands-on work to the {role}{at}.",
    ),
    T.FRESHER: (
        "I am eager to start my career with {who} and am applying for the {role}{at}.",
        "I would like to begin my career as the {role}{at}.",
        "I am applying for the {role}{at} and I am ready to learn quickly.",
    ),
    T.EXPERIENCED: (
        "I am applying for the {role}{at}, and I want to bring my hands-on experience to the work.",
        "I bring hands-on experience to the {role}{at}.",
        "I am applying for the {role}{at} with the practical experience shown below.",
    ),
}
CLOSINGS: dict[str, tuple[str, ...]] = {
    T.PROFESSIONAL: (
        "I would welcome the opportunity to discuss how I can contribute to {who}.",
        "Thank you for considering my application. I look forward to discussing the role.",
        "I would be glad to talk through my experience with you.",
    ),
    T.FORMAL: (
        "Thank you for considering my application. I would welcome the opportunity to discuss "
        "the role further.",
        "I would be grateful for the opportunity to discuss my application at your convenience.",
        "Thank you for your time and consideration.",
    ),
    T.CONCISE: (
        "Thank you for your time.",
        "I am happy to discuss this further.",
        "Thank you for considering my application.",
    ),
    T.ENTHUSIASTIC: (
        "I would love to talk about how I can help {who} grow.",
        "Thank you for reading. I am looking forward to the conversation.",
        "I would be glad to discuss how I can contribute to {who}.",
    ),
    T.FRESHER: (
        "I would welcome the chance to learn from your team and to discuss how I can contribute.",
        "Thank you for considering my application. I am keen to learn and to grow with {who}.",
        "I would be glad to talk about how my work and my learning could help {who}.",
    ),
    T.EXPERIENCED: (
        "I would welcome the chance to discuss how my experience can support {who}.",
        "Thank you for considering my application. I look forward to discussing the role.",
        "I would be glad to walk you through the work I have done in more detail.",
    ),
}
SKILL_LEADS = (
    "My experience includes {skills}.",
    "In my work I have used {skills}.",
    "The skills I bring to this role include {skills}.",
)
ACHIEVEMENT_LEAD = "One example from my work:"
ACHIEVEMENT_LEAD_CONCISE = "For example:"
ANOTHER_LEAD = "Another example:"
SIGN_OFF = "Sincerely,\n[Your name]"
TONE_LABELS = dict(CoverLetter.Tone.choices)


@dataclass
class Draft:
    body: str
    tone: str
    variant: int
    claims: list[str] = field(default_factory=list)
    achievements: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _sentence(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _resume_bullets(resume_text: str) -> list[str]:
    bullets: list[str] = []
    for line in resume_text.splitlines():
        if BULLET_MARKER.match(line):
            cleaned = BULLET_MARKER.sub("", line, count=1).strip()
            if cleaned and cleaned not in bullets:
                bullets.append(cleaned)
    return bullets


def verified_achievements(resume_text: str) -> tuple[list[str], bool]:
    """Achievements that carry a metric or an outcome, quoted from the resume.

    Returns (achievements, verified). When none has a metric or outcome, the resume bullets are
    returned with verified=False, so the caller can say the letter claims no result.
    """
    twin = build_twin(resume_text)
    candidates: list[str] = []
    for item in [*twin.get("achievements", []), *twin.get("projects", [])]:
        text = str(item.get("text", "")).strip()
        if text and text not in candidates:
            candidates.append(text)
    for bullet in _resume_bullets(resume_text):
        if bullet not in candidates:
            candidates.append(bullet)
    verified = [
        text for text in candidates if {"metric", "outcome"} & set(evaluate_bullet(text).present)
    ]
    if verified:
        return verified, True
    return candidates, False


def _display(canonical: str, text: str) -> str:
    """The skill as the text spells it (for example "PostgreSQL"), falling back to canonical."""
    match = re.search(re.escape(canonical), text, re.IGNORECASE) if text else None
    return match.group(0) if match else canonical


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _company_sentences(company_info: str, limit: int) -> list[str]:
    text = " ".join(company_info.split())
    return [s for s in SENTENCE_END.split(text) if s.strip()][:limit]


def build_draft(
    *,
    tone: str,
    resume_text: str,
    job_title: str | None,
    company: str,
    job_raw_text: str | None,
    company_info: str = "",
    variant: int = 0,
) -> Draft:
    if tone not in OPENINGS:
        raise CoverLetterError("invalid_tone", 400, "Choose one of the six tones.")
    index = variant % VARIANTS
    concise = tone == T.CONCISE
    role = job_title or "role"
    at = f" at {company}" if company else ""
    who = company or "your team"

    required: list[str] = []
    if job_raw_text:
        profile = extract_profile(job_title or "", job_raw_text)
        for item in profile.required_skills:
            canonical = normalise_skill(item.text)
            if canonical and canonical not in required:
                required.append(canonical)
    resume_skills = set(find_skills(resume_text))
    claims = [_display(s, resume_text) for s in required if s in resume_skills]
    missing = [_display(s, job_raw_text or "") for s in required if s not in resume_skills]

    achievements, verified = verified_achievements(resume_text)
    if concise:
        achievements = achievements[:1]
    else:
        achievements = achievements[:MAX_BULLETS]

    paragraphs = [OPENINGS[tone][index].format(role=role, at=at, who=who)]
    if claims:
        paragraphs.append(SKILL_LEADS[index].format(skills=_join(claims)))

    years = extract_resume_facts(resume_text).years_claimed
    if tone == T.EXPERIENCED and years:
        paragraphs.append(_sentence(f"I have {years} years of experience"))

    for position, text in enumerate(achievements):
        if concise:
            lead = ACHIEVEMENT_LEAD_CONCISE
        elif position == 0:
            lead = ACHIEVEMENT_LEAD
        else:
            lead = ANOTHER_LEAD
        paragraphs.append(_sentence(f"{lead} {text}"))

    company_lines = _company_sentences(company_info, 1 if concise else MAX_COMPANY_SENTENCES)
    if company_lines:
        paragraphs.append(
            _sentence(f"About {who}, from the details I gathered: {' '.join(company_lines)}")
        )

    paragraphs.append(CLOSINGS[tone][index].format(who=who))
    body = "\n\n".join(paragraphs) + "\n\n" + SIGN_OFF

    notes: list[str] = []
    if missing:
        notes.append(
            "The job asks for "
            + _join(missing)
            + ", which the resume does not name. The letter does not claim it. Add it only "
            "if you have real experience."
        )
    if not verified and achievements:
        notes.append(
            "No resume bullet has a measurable result, so the letter quotes your bullets without "
            "claiming an outcome. Add a result you can verify, such as a number or a "
            "before-and-after."
        )
    if not achievements:
        notes.append("Add resume bullets so the letter has a concrete example to draw on.")
    if tone == T.EXPERIENCED and not years:
        notes.append(
            "The resume states no years of experience, so the letter does not give a number."
        )
    if not job_raw_text:
        notes.append("No job is linked, so the letter is generic.")
    if company_info.strip() and not company_lines:
        notes.append("The company details could not be read as sentences and were not used.")
    return Draft(
        body=body,
        tone=tone,
        variant=index,
        claims=claims,
        achievements=achievements,
        notes=notes,
    )


def unsupported_figures(body: str, sources: list[str]) -> list[str]:
    allowed = {n for text in sources for n in NUMBER.findall(text)}
    return sorted({n for n in NUMBER.findall(body) if n not in allowed})


@transaction.atomic
def draft_letter(
    letter: CoverLetter,
    *,
    actor: Any,
    tone: str | None = None,
    variant: int | None = None,
    company_info: str | None = None,
) -> Draft:
    """Writes or rewrites the body. Each call without a variant moves to the next wording."""
    locked = CoverLetter.objects.select_for_update().get(pk=letter.pk)
    if locked.status == CoverLetter.Status.FINAL:
        raise CoverLetterError(
            "letter_final", 409, "A final letter cannot be redrafted. Change it to draft first."
        )
    version = locked.resume_version
    if version is None:
        raise CoverLetterError(
            "resume_required", 400, "Link a resume version before drafting the letter."
        )
    job = locked.job
    resume_text = version.content_text or ""
    job_text = job.raw_text if job else ""
    chosen_tone = tone or locked.tone
    if company_info is not None:
        locked.company_info = company_info
    if variant is None:
        variant = (locked.variant + 1) % VARIANTS if locked.body else 0
    draft = build_draft(
        tone=chosen_tone,
        resume_text=resume_text,
        job_title=job.title if job else None,
        company=job.company if job else "",
        job_raw_text=job_text or None,
        company_info=locked.company_info,
        variant=variant,
    )
    leftovers = unsupported_figures(draft.body, [resume_text, job_text, locked.company_info])
    if leftovers:  # Never expected: the template only copies text. Refuse rather than ship.
        raise CoverLetterError(
            "unsupported_figure", 422, "The draft contained a figure not found in the sources."
        )
    locked.body = draft.body
    locked.tone = chosen_tone
    locked.variant = draft.variant
    locked.save(update_fields=["body", "tone", "variant", "company_info", "updated_at"])
    record_usage(locked.owner, UsageRecord.Feature.COVER_LETTER)
    record("cover_letter.drafted", actor=actor, obj=locked, metadata={"tone": chosen_tone})
    return draft

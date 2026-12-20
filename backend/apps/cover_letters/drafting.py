"""Grounded cover letter drafts (Phase 15).

A draft uses only text the user already has:
- skills named in the job's requirements AND named in the resume text;
- up to two resume bullets, unchanged;
- the company name and role title from the job record.

Skills missing from the resume are reported as notes, not written into the letter. Every number in
the letter must appear in the resume or the job text, or the draft is refused.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from django.db import transaction

from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.cover_letters.errors import CoverLetterError
from apps.cover_letters.models import CoverLetter
from apps.jobs.matching.job_profile import extract_profile
from apps.jobs.matching.taxonomy import find_skills, normalise_skill

MAX_BULLETS = 2
DRAFT_VERSION = "1.0.0"
NUMBER = re.compile(r"\d+(?:[.,]\d+)?")

OPENINGS = {
    CoverLetter.Tone.FORMAL: "I am writing to apply for the {role}{at}.",
    CoverLetter.Tone.FRIENDLY: "I am excited to apply for the {role}{at}.",
    CoverLetter.Tone.CONFIDENT: "I am a strong candidate for the {role}{at}.",
}
CLOSING = "I would welcome the chance to discuss how I can contribute to {who}."
SIGN_OFF = "Sincerely,\n[Your name]"


@dataclass
class Draft:
    body: str
    claims: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def _sentence(text: str) -> str:
    text = text.strip()
    return text if text.endswith((".", "!", "?")) else text + "."


def _resume_bullets(resume_text: str) -> list[str]:
    bullets = []
    for line in resume_text.splitlines():
        if BULLET_MARKER.match(line):
            cleaned = BULLET_MARKER.sub("", line, count=1).strip()
            if cleaned:
                bullets.append(cleaned)
        if len(bullets) == MAX_BULLETS:
            break
    return bullets


def _display(canonical: str, text: str) -> str:
    """The skill as the text spells it (for example "PostgreSQL"), falling back to canonical."""
    match = re.search(re.escape(canonical), text, re.IGNORECASE) if text else None
    return match.group(0) if match else canonical


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def build_draft(
    *, tone: str, resume_text: str, job_title: str | None, company: str, job_raw_text: str | None
) -> Draft:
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

    paragraphs = [OPENINGS.get(tone, OPENINGS[CoverLetter.Tone.FORMAL]).format(role=role, at=at)]
    if claims:
        paragraphs.append(_sentence(f"My experience includes {_join(claims)}"))
    bullets = _resume_bullets(resume_text)
    for index, bullet in enumerate(bullets):
        lead = "One example from my work:" if index == 0 else "Another example:"
        paragraphs.append(_sentence(f"{lead} {bullet}"))
    paragraphs.append(CLOSING.format(who=who))
    body = "\n\n".join(paragraphs) + "\n\n" + SIGN_OFF

    notes: list[str] = []
    if missing:
        notes.append(
            "The job asks for "
            + _join(missing)
            + ", which the resume does not name. The letter does not claim it. Add it only "
            "if you have real experience."
        )
    if not bullets:
        notes.append("Add resume bullets so the letter has a concrete example to draw on.")
    if not job_raw_text:
        notes.append("No job is linked, so the letter is generic.")
    return Draft(body=body, claims=claims, notes=notes)


def unsupported_figures(body: str, sources: list[str]) -> list[str]:
    allowed = {n for text in sources for n in NUMBER.findall(text)}
    return sorted({n for n in NUMBER.findall(body) if n not in allowed})


@transaction.atomic
def draft_letter(letter: CoverLetter, *, actor: Any) -> Draft:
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
    draft = build_draft(
        tone=locked.tone,
        resume_text=resume_text,
        job_title=job.title if job else None,
        company=job.company if job else "",
        job_raw_text=job_text or None,
    )
    leftovers = unsupported_figures(draft.body, [resume_text, job_text])
    if leftovers:  # Never expected: the template only copies text. Refuse rather than ship.
        raise CoverLetterError(
            "unsupported_figure", 422, "The draft contained a figure not found in the sources."
        )
    locked.body = draft.body
    locked.save(update_fields=["body", "updated_at"])
    return draft

"""Formatting and grammar rules. Grammar is rule-based; spelling is not checked (no dictionary

bundled)."""

from __future__ import annotations

import re

from apps.analysis.scoring.document import ResumeDocument
from apps.analysis.scoring.lexicons import (
    BULLET_MARKER,
    DOUBLE_SPACE_BETWEEN_WORDS,
    DOUBLED_WORD,
    FIRST_PERSON,
    MONTH_NAME_DATE,
    NUMERIC_DATE,
    SPACE_BEFORE_PUNCT,
)
from apps.analysis.scoring.model import JobContext, Outcome, Severity, draft, rule

FORMATTING = "formatting"
GRAMMAR = "grammar"


@rule("fmt.length", FORMATTING, 10, title="Resume length", passed="Length is in the typical range.")
def length(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    words = doc.word_count
    if 350 <= words <= 900:
        return Outcome(1.0)
    if 250 <= words < 350 or 900 < words <= 1100:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    f"Resume length is {words} words",
                    "Typical one- to two-page resumes fall between about 350 and 900 words.",
                    "Tighten or expand sections so the length matches the experience level.",
                ),
            ),
        )
    if words < 250:
        return Outcome(
            0.0,
            (
                draft(
                    Severity.MEDIUM,
                    f"Resume is short ({words} words)",
                    "Very short resumes usually lack the detail a reviewer needs.",
                    "Describe responsibilities and outcomes for each role, where that is accurate.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.LOW,
                f"Resume is long ({words} words)",
                "Long resumes are harder to scan and may exceed what reviewers read.",
                "Remove older or less relevant items.",
            ),
        ),
    )


@rule(
    "fmt.date_format",
    FORMATTING,
    10,
    title="Consistent date format",
    passed="Dates use one consistent format.",
)
def date_format(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    named = len(MONTH_NAME_DATE.findall(doc.text))
    numeric = len(NUMERIC_DATE.findall(doc.text))
    if named == 0 and numeric == 0:
        return Outcome(None, na_reason="No month-level dates found.")
    if named and numeric:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.MEDIUM,
                    "Dates use mixed formats",
                    f"{named} dates are written with month names and {numeric} as numbers.",
                    "Use one format throughout, such as 'Jan 2022 - Mar 2024'.",
                ),
            ),
        )
    return Outcome(1.0)


@rule(
    "fmt.bullet_style",
    FORMATTING,
    5,
    title="Consistent bullet style",
    passed="One bullet style is used.",
)
def bullet_style(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    markers = set()
    for line in doc.lines:
        match = BULLET_MARKER.match(line)
        if match:
            marker = match.group("marker")
            markers.add("number" if marker[0].isdigit() else marker)
    if not markers:
        return Outcome(None, na_reason="No bullet points found.")
    if len(markers) >= 2:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    f"{len(markers)} different bullet styles",
                    "Mixed bullet markers look unpolished and can parse inconsistently.",
                    "Use one bullet marker throughout.",
                ),
            ),
        )
    return Outcome(1.0)


@rule(
    "fmt.heading_style",
    FORMATTING,
    5,
    title="Consistent heading style",
    passed="Headings use one capitalisation style.",
)
def heading_style(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    headings = [s.heading for s in doc.sections if s.heading]
    if len(headings) < 2:
        return Outcome(None, na_reason="Fewer than two headings to compare.")
    styles = {"upper" if h.isupper() else "title" if h.istitle() else "mixed" for h in headings}
    if len(styles) >= 2:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.LOW,
                    "Headings use mixed capitalisation",
                    "Headings in different styles look inconsistent.",
                    "Use either ALL CAPS or Title Case for every heading.",
                ),
            ),
        )
    return Outcome(1.0)


@rule("fmt.spacing", FORMATTING, 5, title="Regular spacing", passed="Spacing is regular.")
def spacing(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    issues = len(re.findall(r"\n\s*\n\s*\n", doc.text)) + len(re.findall(r"\S {3,}\S", doc.text))
    if issues <= 2:
        return Outcome(1.0)
    fraction = 0.5 if issues <= 8 else 0.0
    return Outcome(
        fraction,
        (
            draft(
                Severity.LOW,
                f"Irregular spacing in {issues} places",
                "Large gaps or extra blank lines can shift text when a resume is parsed.",
                "Use single spacing and a consistent tab or margin layout.",
            ),
        ),
    )


@rule(
    "grammar.repeated_words",
    GRAMMAR,
    5,
    title="No repeated words",
    passed="No doubled words were found.",
    confidence="high",
)
def repeated_words(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    hits = [m.group(0) for m in DOUBLED_WORD.finditer(doc.text) if m.group(1).lower() != "that"]
    if not hits:
        return Outcome(1.0)
    fraction = 0.5 if len(hits) <= 2 else 0.0
    drafts = tuple(
        draft(
            Severity.MEDIUM,
            f"Repeated word: '{h}'",
            "A doubled word is usually a typing error.",
            "Remove the repeated word.",
            source=h,
        )
        for h in hits[:5]
    )
    return Outcome(fraction, drafts)


@rule(
    "grammar.sentence_capitalisation",
    GRAMMAR,
    5,
    title="Bullets start with a capital letter",
    passed="Bullets start with capital letters.",
)
def sentence_capitalisation(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = [
        b
        for b in doc.bullets(
            ("experience", "projects", "achievements", "summary", "objective", "education", "other")
        )
        if len(b.text.split()) >= 3
    ]
    if len(bullets) < 3:
        return Outcome(None, na_reason="Fewer than three sentences to check.")
    lower = [b for b in bullets if next((c for c in b.text if c.isalpha()), "").islower()]
    share = len(lower) / len(bullets)
    if share <= 0.05:
        return Outcome(1.0)
    fraction = 0.5 if share <= 0.2 else 0.0
    drafts = tuple(
        draft(
            Severity.LOW,
            "Bullet starts with a lowercase letter",
            "Starting a bullet in lowercase reads as unfinished.",
            "Capitalise the first word.",
            source=b.text,
            ref=b.ref,
        )
        for b in lower[:5]
    )
    return Outcome(fraction, drafts)


@rule(
    "grammar.spacing_punctuation",
    GRAMMAR,
    5,
    title="Spacing and punctuation",
    passed="No spacing or punctuation problems found.",
)
def spacing_punctuation(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    issues = len(DOUBLE_SPACE_BETWEEN_WORDS.findall(doc.text)) + len(
        SPACE_BEFORE_PUNCT.findall(doc.text)
    )
    if issues <= 2:
        return Outcome(1.0)
    fraction = 0.5 if issues <= 6 else 0.0
    return Outcome(
        fraction,
        (
            draft(
                Severity.LOW,
                f"{issues} spacing or punctuation issues",
                "Stray spaces before punctuation or double spaces between words.",
                "Remove the extra spaces.",
            ),
        ),
    )


@rule(
    "grammar.first_person",
    GRAMMAR,
    3,
    title="Achievement bullets avoid first person",
    passed="Bullets avoid first-person pronouns.",
)
def first_person(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    bullets = doc.bullets()
    if not bullets:
        return Outcome(None, na_reason="No bullet points to check.")
    hits = [b for b in bullets if FIRST_PERSON.search(b.text)]
    share = len(hits) / len(bullets)
    if share == 0:
        return Outcome(1.0)
    fraction = 0.5 if share <= 0.1 else 0.0
    drafts = tuple(
        draft(
            Severity.LOW,
            "Bullet uses first-person pronouns",
            "Resume bullets usually omit 'I', 'my' and 'me'.",
            "Start with an action verb and drop the pronoun.",
            source=b.text,
            ref=b.ref,
        )
        for b in hits[:5]
    )
    return Outcome(fraction, drafts)

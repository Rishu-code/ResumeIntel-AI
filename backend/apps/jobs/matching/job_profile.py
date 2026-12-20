"""Extracts structured requirements from a job description. Every item keeps its source line."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from apps.analysis.scoring.lexicons import STOPWORDS, TOKEN
from apps.jobs.matching.taxonomy import (
    DEGREE_LEVELS,
    DEGREE_PATTERNS,
    KNOWN_CERTIFICATIONS,
    find_skills,
)

REQUIRED_HEADING = re.compile(
    r"\b(requirements?|qualifications?|must[- ]have|required|minimum)\b", re.I
)
PREFERRED_HEADING = re.compile(
    r"\b(preferred|nice[- ]to[- ]have|bonus|desirable|optional|plus)\b", re.I
)
RESPONSIBILITY_HEADING = re.compile(r"\b(responsibilit(?:y|ies)|what you will do|duties)\b", re.I)
YEARS = re.compile(r"(\d{1,2})\s*\+?\s*(?:years?|yrs?)", re.I)
BULLET = re.compile(r"^\s*(?:[-*\u2022\u25aa\u25e6]|\d+[.)])\s+")
MAX_TERMS = 25


@dataclass(frozen=True)
class SourcedItem:
    text: str
    source_line: int


@dataclass(frozen=True)
class JobProfile:
    title: str
    required_skills: tuple[SourcedItem, ...] = ()
    preferred_skills: tuple[SourcedItem, ...] = ()
    min_years: int | None = None
    years_line: int | None = None
    degree_level: str | None = None
    degree_line: int | None = None
    certifications: tuple[SourcedItem, ...] = ()
    responsibilities: tuple[SourcedItem, ...] = ()
    terms: tuple[str, ...] = ()
    title_terms: tuple[str, ...] = field(default=())


def _section_for(line: str, current: str) -> str:
    stripped = line.strip().rstrip(":")
    if len(stripped.split()) <= 6 and not BULLET.match(line):
        if PREFERRED_HEADING.search(stripped):
            return "preferred"
        if RESPONSIBILITY_HEADING.search(stripped):
            return "responsibilities"
        if REQUIRED_HEADING.search(stripped):
            return "required"
    return current


def extract_profile(title: str, raw_text: str) -> JobProfile:
    lines = [line for line in raw_text.splitlines() if line.strip()]
    section = "required"
    required: list[SourcedItem] = []
    preferred: list[SourcedItem] = []
    responsibilities: list[SourcedItem] = []
    certifications: list[SourcedItem] = []
    min_years: int | None = None
    years_line: int | None = None
    degree_level: str | None = None
    degree_line: int | None = None

    for number, line in enumerate(lines, start=1):
        section = _section_for(line, section)
        body = BULLET.sub("", line).strip()
        if not body:
            continue
        if section == "responsibilities" and not RESPONSIBILITY_HEADING.search(body):
            responsibilities.append(SourcedItem(body, number))
        skill_text = body.lower()
        for cert in KNOWN_CERTIFICATIONS:
            skill_text = skill_text.replace(cert, " ")
        for skill in find_skills(skill_text):
            item = SourcedItem(skill, number)
            if section == "preferred":
                preferred.append(item)
            elif section == "required":
                required.append(item)
        years = YEARS.search(body)
        if years and min_years is None and section != "preferred":
            min_years = int(years.group(1))
            years_line = number
        for level, pattern in DEGREE_PATTERNS.items():
            if pattern.search(body) and (
                degree_level is None or DEGREE_LEVELS[level] > DEGREE_LEVELS[degree_level]
            ):
                degree_level = level
                degree_line = number
        lowered = body.lower()
        for cert in KNOWN_CERTIFICATIONS:  # longest names come first, so one match per line
            if cert in lowered:
                certifications.append(SourcedItem(cert, number))
                break

    required = _unique(required)
    required_names = {i.text for i in required}
    preferred = [i for i in _unique(preferred) if i.text not in required_names]
    tokens = [t for t in TOKEN.findall(raw_text.lower()) if len(t) >= 3 and t not in STOPWORDS]
    counts: dict[str, int] = {}
    for token in tokens:
        counts[token] = counts.get(token, 0) + 1
    ranked = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
    title_terms = tuple(
        dict.fromkeys(t for t in TOKEN.findall(title.lower()) if len(t) >= 3 and t not in STOPWORDS)
    )
    return JobProfile(
        title=title,
        required_skills=tuple(required),
        preferred_skills=tuple(preferred),
        min_years=min_years,
        years_line=years_line,
        degree_level=degree_level,
        degree_line=degree_line,
        certifications=tuple(_unique(certifications)),
        responsibilities=tuple(_unique(responsibilities)),
        terms=tuple(term for term, _ in ranked[:MAX_TERMS]),
        title_terms=title_terms,
    )


def _unique(items: list[SourcedItem]) -> list[SourcedItem]:
    seen: set[str] = set()
    result: list[SourcedItem] = []
    for item in items:
        if item.text not in seen:
            seen.add(item.text)
            result.append(item)
    return result

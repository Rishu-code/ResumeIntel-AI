"""Resume Digital Twin (FR-901): a structured, sourced model of one resume version.

The twin is derived from the text on every request, so it stays in sync with the latest version.
Every item keeps the line number it came from. Nothing is inferred beyond the text: no dates,
employers or skills are added. The export is checked against TWIN_SCHEMA.
"""

from __future__ import annotations

from typing import Any

from apps.analysis.evidence import evaluate_bullet
from apps.analysis.scoring.document import ResumeDocument, build_document
from apps.analysis.scoring.lexicons import BULLET_MARKER
from apps.jobs.matching.taxonomy import DEGREE_PATTERNS, KNOWN_CERTIFICATIONS, find_skills

TWIN_VERSION = "1.0.0"

_ITEM = {
    "type": "object",
    "required": ["text", "line"],
    "properties": {
        "text": {"type": "string", "maxLength": 1000},
        "line": {"type": "integer", "minimum": 1},
    },
    "additionalProperties": False,
}
_BULLET = {
    "type": "object",
    "required": ["text", "line", "elements_present", "elements_missing"],
    "properties": {
        "text": {"type": "string", "maxLength": 1000},
        "line": {"type": "integer", "minimum": 1},
        "elements_present": {"type": "array", "items": {"type": "string"}},
        "elements_missing": {"type": "array", "items": {"type": "string"}},
    },
    "additionalProperties": False,
}
TWIN_SCHEMA: dict[str, Any] = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "$id": "https://resumeintel.ai/schemas/resume-twin-1.0.0.json",
    "title": "ResumeIntel resume digital twin",
    "type": "object",
    "required": [
        "schema_version",
        "roles",
        "skills",
        "education",
        "certifications",
        "projects",
        "achievements",
    ],
    "properties": {
        "schema_version": {"const": TWIN_VERSION},
        "roles": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["heading", "bullets"],
                "properties": {
                    "heading": {"anyOf": [_ITEM, {"type": "null"}]},
                    "bullets": {"type": "array", "items": _BULLET},
                },
                "additionalProperties": False,
            },
        },
        "skills": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["name", "line"],
                "properties": {
                    "name": {"type": "string", "maxLength": 100},
                    "line": {"type": "integer", "minimum": 1},
                },
                "additionalProperties": False,
            },
        },
        "education": {
            "type": "array",
            "items": {
                "type": "object",
                "required": ["text", "line", "degree_level"],
                "properties": {
                    "text": {"type": "string", "maxLength": 1000},
                    "line": {"type": "integer", "minimum": 1},
                    "degree_level": {"type": ["string", "null"]},
                },
                "additionalProperties": False,
            },
        },
        "certifications": {"type": "array", "items": _ITEM},
        "projects": {"type": "array", "items": _BULLET},
        "achievements": {"type": "array", "items": _BULLET},
    },
    "additionalProperties": False,
}


def _numbered(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _line_of(numbered: list[str], wanted: str) -> int:
    """1-based line of the first numbered line that equals or contains `wanted`."""
    for index, line in enumerate(numbered):
        if line == wanted:
            return index + 1
    for index, line in enumerate(numbered):
        if wanted and wanted in line:
            return index + 1
    return 1


def _bullet(text: str, raw: str, numbered: list[str]) -> dict[str, Any]:
    evaluation = evaluate_bullet(text)
    return {
        "text": text,
        "line": _line_of(numbered, raw),
        "elements_present": list(evaluation.present),
        "elements_missing": list(evaluation.missing),
    }


def _bullets_in(doc: ResumeDocument, kind: str, numbered: list[str]) -> list[dict[str, Any]]:
    return [_bullet(b.text, b.text, numbered) for b in doc.bullets((kind,))]


def _roles(doc: ResumeDocument, numbered: list[str]) -> list[dict[str, Any]]:
    section = doc.section("experience")
    if section is None:
        return []
    roles: list[dict[str, Any]] = []
    for line in section.lines:
        marker = BULLET_MARKER.match(line)
        if marker is None and (not roles or roles[-1]["bullets"]):
            # A non-bullet line after bullets starts a new role; the first one may follow nothing.
            roles.append(
                {"heading": {"text": line, "line": _line_of(numbered, line)}, "bullets": []}
            )
            continue
        if marker is None:
            roles[-1]["heading"] = {"text": line, "line": _line_of(numbered, line)}
            continue
        if not roles:
            roles.append({"heading": None, "bullets": []})
        text = line[marker.end() :].strip()
        roles[-1]["bullets"].append(_bullet(text, line, numbered))
    return roles


def build_twin(text: str, rows: list[dict[str, object]] | None = None) -> dict[str, Any]:
    doc = build_document(text, rows)
    numbered = _numbered(text)

    skills: list[dict[str, Any]] = []
    seen: set[str] = set()
    skill_section = doc.section("skills")
    skill_lines = skill_section.lines if skill_section is not None else tuple(doc.lines)
    for line in skill_lines:
        for name in find_skills(line):
            if name not in seen:
                seen.add(name)
                skills.append({"name": name, "line": _line_of(numbered, line)})

    education: list[dict[str, Any]] = []
    edu = doc.section("education")
    for line in edu.lines if edu is not None else ():
        level = next((lvl for lvl, pat in DEGREE_PATTERNS.items() if pat.search(line)), None)
        education.append({"text": line, "line": _line_of(numbered, line), "degree_level": level})

    certifications: list[dict[str, Any]] = []
    for line in doc.lines:
        lowered = line.lower()
        for cert in KNOWN_CERTIFICATIONS:
            if cert in lowered and all(c["text"] != cert for c in certifications):
                certifications.append({"text": cert, "line": _line_of(numbered, line)})
                break

    return {
        "schema_version": TWIN_VERSION,
        "roles": _roles(doc, numbered),
        "skills": skills,
        "education": education,
        "certifications": certifications,
        "projects": _bullets_in(doc, "projects", numbered),
        "achievements": _bullets_in(doc, "achievements", numbered),
    }


def validate_twin(twin: dict[str, Any]) -> None:
    from jsonschema import Draft202012Validator

    Draft202012Validator(TWIN_SCHEMA).validate(twin)

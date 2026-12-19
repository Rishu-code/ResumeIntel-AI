"""Parsing pipeline: extract text, detect sections, extract validated fields.

This module does not touch the database or the file store. It takes bytes and returns a result, so
it can be tested directly and called from a Celery task.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from apps.resumes.models import MAX_RESUME_TEXT_CHARS
from apps.resumes.parsing.errors import ResumeParseError
from apps.resumes.parsing.extraction import ExtractedDocument, extract
from apps.resumes.parsing.fields import build_parsed
from apps.resumes.parsing.nlp import load_nlp, model_label
from apps.resumes.parsing.schemas import ParsedResume
from apps.resumes.parsing.sections import Line, Section, detect_sections, lines_from


@dataclass
class ParseOutcome:
    parsed: ParsedResume
    text: str
    sections: list[Section]
    pages: list[dict[str, Any]]


def parse_document(data: bytes, fmt: str) -> ParseOutcome:
    document: ExtractedDocument = extract(data, fmt)
    text = document.text
    if not text:
        raise ResumeParseError("empty_document")
    if len(text) > MAX_RESUME_TEXT_CHARS:
        raise ResumeParseError("document_too_large")

    lines: list[Line] = lines_from(document)
    sections = detect_sections(lines)
    nlp = load_nlp()
    parsed = build_parsed(document, lines, sections, nlp, model_label(nlp))
    return ParseOutcome(
        parsed=parsed,
        text=text,
        sections=sections,
        pages=document.as_json(),
    )

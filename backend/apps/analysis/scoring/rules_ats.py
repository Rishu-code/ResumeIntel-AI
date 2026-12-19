"""ATS compatibility rules: whether a parser can read the text and find the standard parts."""

from __future__ import annotations

import re
import unicodedata
from collections import Counter

from apps.analysis.scoring.document import ResumeDocument
from apps.analysis.scoring.lexicons import (
    EMAIL,
    PHONE,
    PROFILE_LINK,
    STOPWORDS,
    TOKEN,
)
from apps.analysis.scoring.model import (
    JobContext,
    Outcome,
    Severity,
    draft,
    rule,
)

CATEGORY = "ats_compatibility"
COLUMN_GAP = re.compile(r"\S\s{6,}\S")


@rule(
    "ats.machine_readable_text",
    CATEGORY,
    10,
    title="Text is machine-readable",
    passed="Enough machine-readable text was extracted.",
)
def machine_readable_text(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.is_empty:
        return Outcome(
            0.0,
            (
                draft(
                    Severity.CRITICAL,
                    "No machine-readable text found",
                    "The file produced no text. Parsers cannot read scanned images or image-only "
                    "pages.",
                    "Export a text-based PDF or DOCX from your editor instead of a scan or photo.",
                ),
            ),
        )
    words = doc.word_count
    if words >= 150:
        return Outcome(1.0)
    if words >= 50:
        return Outcome(
            0.5,
            (
                draft(
                    Severity.MEDIUM,
                    f"Only {words} words of text were extracted",
                    "A very short text layer can mean content is missing from the parsed copy.",
                    "Check that every section is selectable text in the exported file.",
                ),
            ),
        )
    return Outcome(
        0.0,
        (
            draft(
                Severity.HIGH,
                f"Only {words} words of text were extracted",
                "Most of the resume is not available as text to a parser.",
                "Re-export the resume as a text-based PDF or DOCX.",
            ),
        ),
    )


@rule(
    "ats.standard_headings",
    CATEGORY,
    10,
    title="Standard section headings",
    passed="Experience, education and skills use standard headings.",
)
def standard_headings(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    required = (
        ("experience", "Experience", Severity.HIGH),
        ("education", "Education", Severity.MEDIUM),
        ("skills", "Skills", Severity.MEDIUM),
    )
    drafts = []
    present = 0
    for kind, label, severity in required:
        if doc.has_section(kind):
            present += 1
        else:
            drafts.append(
                draft(
                    severity,
                    f"No '{label}' heading found",
                    "Parsers and recruiters look for standard headings to find each part of the "
                    "resume.",
                    f"Add a plain '{label}' heading above that section.",
                )
            )
    return Outcome(present / len(required), tuple(drafts))


@rule(
    "ats.contact_info",
    CATEGORY,
    10,
    title="Contact information",
    passed="Email, phone and a profile link are present.",
)
def contact_info(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    checks = (
        (
            4,
            bool(EMAIL.search(doc.text)),
            Severity.HIGH,
            "No email address found",
            "Add an email address in the header as plain text.",
            "Ask whether your header is inside a text box or image; move it into the body.",
        ),
        (
            3,
            bool(PHONE.search(doc.text)),
            Severity.MEDIUM,
            "No phone number found",
            "Add a phone number with country code in the header.",
            "",
        ),
        (
            3,
            bool(PROFILE_LINK.search(doc.text)),
            Severity.LOW,
            "No profile link found",
            "Add a LinkedIn, GitHub or portfolio URL as plain text.",
            "",
        ),
    )
    earned = 0
    drafts = []
    for points, found, severity, message, suggestion, _ in checks:
        if found:
            earned += points
        else:
            drafts.append(
                draft(
                    severity,
                    message,
                    "Recruiters and parsers use contact details to identify and reach the "
                    "candidate.",
                    suggestion,
                )
            )
    return Outcome(earned / 10, tuple(drafts))


@rule(
    "ats.tables_and_graphics",
    CATEGORY,
    10,
    title="No table-like layout in the text",
    passed="No table-like layout was detected in the text.",
)
def tables_and_graphics(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    # Graphics cannot be seen in extracted text, so only table-like text is checked here.
    table_lines = [line for line in doc.lines if line.count("|") >= 2 or "\t" in line]
    count = len(table_lines)
    drafts = tuple(
        draft(
            Severity.HIGH,
            "Table-like layout detected",
            "Tables often parse into scrambled rows, so skills and dates can be read in the "
            "wrong place.",
            "Replace the table with a plain list of lines separated by commas or bullets.",
            source=line,
            ref=f"text:line:{index}",
        )
        for index, line in enumerate(table_lines[:5], start=1)
    )
    if count >= 3:
        return Outcome(0.0, drafts)
    if count >= 1:
        return Outcome(0.5, drafts)
    return Outcome(1.0)


@rule(
    "ats.multi_column_layout",
    CATEGORY,
    10,
    title="Single-column reading order",
    passed="Text reads in a single column.",
)
def multi_column_layout(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    # Heuristic: several lines with two text runs separated by a wide gap suggest two columns.
    lines = doc.lines
    gapped = [line for line in lines if COLUMN_GAP.search(line)]
    if len(gapped) >= 4 and len(gapped) / len(lines) >= 0.25:
        fraction = 0.0
    elif len(gapped) >= 2:
        fraction = 0.5
    else:
        return Outcome(1.0)
    drafts = tuple(
        draft(
            Severity.HIGH if fraction == 0 else Severity.MEDIUM,
            "Text may be laid out in multiple columns",
            "Parsers can read side-by-side columns in the wrong order, mixing job titles with "
            "dates.",
            "Use a single-column layout for the body of the resume.",
            source=line,
            ref=f"text:line:{index}",
        )
        for index, line in enumerate(gapped[:5], start=1)
    )
    return Outcome(fraction, drafts)


@rule(
    "ats.special_characters",
    CATEGORY,
    5,
    title="Few decorative symbols",
    passed="Few decorative symbols are used.",
)
def special_characters(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    symbols = [ch for ch in doc.text if unicodedata.category(ch) in {"So", "Sk"}]
    count = len(symbols)
    if count <= 2:
        return Outcome(1.0)
    fraction = 0.5 if count <= 10 else 0.0
    sample = "".join(dict.fromkeys(symbols))[:10]
    return Outcome(
        fraction,
        (
            draft(
                Severity.LOW,
                f"{count} decorative symbols found",
                "Icons and symbols such as stars or check marks are often dropped or garbled by "
                "parsers.",
                "Replace decorative symbols with plain bullets or words.",
                source=sample,
            ),
        ),
    )


@rule(
    "ats.keyword_stuffing",
    CATEGORY,
    10,
    title="No keyword stuffing",
    passed="No single term dominates the text.",
)
def keyword_stuffing(doc: ResumeDocument, job: JobContext | None) -> Outcome:
    tokens = [t for t in TOKEN.findall(doc.text.lower()) if len(t) >= 3 and t not in STOPWORDS]
    if len(tokens) < 40:
        return Outcome(None, na_reason="Too few content words to measure repetition.")
    term, count = Counter(tokens).most_common(1)[0]
    share = count / len(tokens)
    if share <= 0.05:
        return Outcome(1.0)
    fraction = 0.5 if share <= 0.08 else 0.0
    return Outcome(
        fraction,
        (
            draft(
                Severity.MEDIUM,
                f"'{term}' makes up {share:.0%} of content words",
                "Repeating one term many times reads as keyword stuffing and can count against a "
                "resume.",
                "Keep each skill where it is used in context and remove repeated copies.",
                source=term,
            ),
        ),
    )

"""Resume section detection. A heading is a short line that matches a known section name."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from apps.resumes.parsing.extraction import BBox, ExtractedDocument

MAX_HEADING_CHARS = 60
MAX_HEADING_WORDS = 6

# Section kind -> heading pattern. Matching is case-insensitive and must cover the whole heading.
HEADING_PATTERNS: dict[str, str] = {
    "summary": r"(?:professional |career |executive |personal )?(?:summary|profile|about( me)?)",
    "objective": r"(?:career |professional )?objective",
    "experience": (
        r"(?:work |professional |relevant |industry )?(?:experience|employment( history)?|"
        r"work history|career history)"
    ),
    "education": r"(?:education(?: and training)?|academic (?:background|qualifications))",
    "skills": r"(?:technical |core |key )?(?:skills|technologies|tech stack|competencies)",
    "soft_skills": r"(?:soft |interpersonal |personal )skills",
    "projects": r"(?:personal |academic |key |selected )?projects?",
    "certifications": r"(?:certifications?|licen[cs]es?(?: and certifications)?|certificates?)",
    "achievements": r"(?:achievements?|awards?(?: and honou?rs)?|honou?rs|accomplishments?)",
    "languages": r"languages?",
}
_COMPILED = {kind: re.compile(pattern, re.IGNORECASE) for kind, pattern in HEADING_PATTERNS.items()}
_INLINE = {
    kind: re.compile(rf"^\s*({pattern})\s*:\s*(\S.*)$", re.IGNORECASE)
    for kind, pattern in HEADING_PATTERNS.items()
}
_EDGE_PUNCTUATION = " \t*#-\u2013\u2014|\u2022\u00b7:_"


@dataclass(frozen=True)
class Line:
    text: str
    page: int | None
    bbox: BBox | None


@dataclass
class Section:
    kind: str  # one of HEADING_PATTERNS keys, "other", or "header" (text before the first heading)
    heading: str
    lines: list[Line] = field(default_factory=list)

    @property
    def body(self) -> str:
        return "\n".join(line.text for line in self.lines).strip()

    @property
    def first_page(self) -> int | None:
        return self.lines[0].page if self.lines else None


_CONTINUATION_ENDINGS = ("-", "\u2013", "\u2014", "to", "|", "@", ",", "at")


def lines_from(document: ExtractedDocument) -> list[Line]:
    """Split blocks into lines. A line that ends mid-phrase (for example "2021 -") joins the next
    line of the same block, so a date range or title that wraps in a narrow column stays whole."""
    lines: list[Line] = []
    for page in document.pages:
        for block in page.blocks:
            pending: str | None = None
            for raw in block.text.splitlines():
                text = raw.strip()
                if not text:
                    continue
                if pending is not None:
                    text = f"{pending} {text}"
                    pending = None
                if text.endswith(_CONTINUATION_ENDINGS) and len(text) < 120:
                    pending = text
                    continue
                lines.append(Line(text=text, page=page.number, bbox=block.bbox))
            if pending is not None:
                lines.append(Line(text=pending, page=page.number, bbox=block.bbox))
    return lines


def _as_heading(line: str) -> tuple[str, str, str] | None:
    """Return (kind, heading, inline_body) when the line is a heading, otherwise None."""
    candidate = line.strip(_EDGE_PUNCTUATION)
    if not candidate or len(candidate) > MAX_HEADING_CHARS:
        return None
    if len(candidate.split()) > MAX_HEADING_WORDS:
        return None
    for kind, pattern in _COMPILED.items():
        if pattern.fullmatch(candidate):
            return kind, candidate, ""
    for kind, pattern in _INLINE.items():
        match = pattern.match(line.strip(_EDGE_PUNCTUATION))
        if match and len(match.group(1)) <= 40:
            return kind, match.group(1).strip(), match.group(2).strip()
    return None


def _looks_like_unknown_heading(line: str, current_kind: str) -> bool:
    """An all-caps short line after the first heading starts a section we do not map."""
    if current_kind == "header":
        return False
    words = line.split()
    return (
        1 <= len(words) <= 4
        and len(line) <= 40
        and line.isupper()
        and not re.search(r"[\d@]", line)
    )


def detect_sections(lines: list[Line]) -> list[Section]:
    sections: list[Section] = [Section(kind="header", heading="")]
    for line in lines:
        heading = _as_heading(line.text)
        if heading is not None:
            kind, title, inline = heading
            sections.append(Section(kind=kind, heading=title))
            if inline:
                sections[-1].lines.append(Line(inline, line.page, line.bbox))
            continue
        if _looks_like_unknown_heading(line.text, sections[-1].kind):
            sections.append(Section(kind="other", heading=line.text.strip()))
            continue
        sections[-1].lines.append(line)
    return [section for section in sections if section.lines or section.kind != "header"]

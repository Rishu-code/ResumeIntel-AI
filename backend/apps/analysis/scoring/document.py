"""The resume as the rules see it: whole text plus section views. Built only from stored text."""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from apps.analysis.scoring.lexicons import BULLET_MARKER, WORD
from apps.resumes.parsing.sections import HEADING_PATTERNS, MAX_HEADING_WORDS

BULLET_KINDS = frozenset({"experience", "projects", "achievements"})
_HEADING_RES = {
    kind: re.compile(rf"(?:{pattern})", re.IGNORECASE) for kind, pattern in HEADING_PATTERNS.items()
}
_EDGE = " \t*#-\u2013\u2014|\u2022\u00b7:_"


@dataclass(frozen=True)
class SectionView:
    kind: str
    heading: str
    position: int
    lines: tuple[str, ...]

    @property
    def ref(self) -> str:
        return f"section:{self.kind}:{self.position}"

    @property
    def text(self) -> str:
        return "\n".join(self.lines)


@dataclass(frozen=True)
class Bullet:
    text: str
    marked: bool
    kind: str
    ref: str


@dataclass(frozen=True)
class ResumeDocument:
    text: str
    sections: tuple[SectionView, ...] = field(default_factory=tuple)

    @property
    def is_empty(self) -> bool:
        return not self.text.strip()

    @property
    def lines(self) -> list[str]:
        return [line.strip() for line in self.text.splitlines() if line.strip()]

    @property
    def word_count(self) -> int:
        return len(WORD.findall(self.text))

    def section(self, kind: str) -> SectionView | None:
        return next((s for s in self.sections if s.kind == kind), None)

    def has_section(self, kind: str) -> bool:
        section = self.section(kind)
        return section is not None and bool(section.lines)

    def bullets(self, kinds: Iterable[str] = BULLET_KINDS) -> list[Bullet]:
        """Marked lines in the given sections. Unmarked sections fall back to lines of 6+ words."""
        wanted = set(kinds)
        found: list[Bullet] = []
        for section in self.sections:
            if section.kind not in wanted:
                continue
            marked = [line for line in section.lines if BULLET_MARKER.match(line)]
            for index, line in enumerate(section.lines, start=1):
                is_marked = bool(BULLET_MARKER.match(line))
                if marked and not is_marked:
                    continue
                if not marked and len(line.split()) < 6:
                    continue
                cleaned = BULLET_MARKER.sub("", line).strip()
                if cleaned:
                    found.append(
                        Bullet(cleaned, is_marked, section.kind, f"{section.ref}:line-{index}")
                    )
        return found


def _clean_heading(line: str) -> str:
    return line.strip(_EDGE)


def _heading_kind(line: str) -> str | None:
    text = _clean_heading(line)
    if not text or len(text.split()) > MAX_HEADING_WORDS or len(text) > 60:
        return None
    for kind, pattern in _HEADING_RES.items():
        if pattern.fullmatch(text):
            return kind
    return None


def sections_from_text(text: str) -> tuple[SectionView, ...]:
    """Split plain text at known headings. Text before the first heading becomes 'header'."""
    buckets: list[tuple[str, str, list[str]]] = [("header", "", [])]
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        kind = _heading_kind(line)
        if kind is not None:
            buckets.append((kind, _clean_heading(line), []))
        else:
            buckets[-1][2].append(line)
    return tuple(
        SectionView(kind=kind, heading=heading, position=index, lines=tuple(lines))
        for index, (kind, heading, lines) in enumerate(buckets, start=1)
        if lines or kind != "header"
    )


def build_document(text: str, rows: Sequence[dict[str, object]] | None = None) -> ResumeDocument:
    """Use stored section rows when present (uploads); otherwise detect headings in the text."""
    if rows:
        views = tuple(
            SectionView(
                kind=str(row["kind"]),
                heading=str(row.get("heading", "")),
                position=int(row["position"]),
                lines=tuple(
                    line.strip() for line in str(row.get("body", "")).splitlines() if line.strip()
                ),
            )
            for row in sorted(rows, key=lambda r: int(r["position"]))
        )
        return ResumeDocument(text=text, sections=views)
    return ResumeDocument(text=text, sections=sections_from_text(text))

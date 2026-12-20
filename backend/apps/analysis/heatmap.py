"""Line-level heatmap and version comparison. Pure functions over text and stored issues.

Colours map to statuses: red = high_priority (critical or high issue), yellow = needs_improvement
(medium), blue = optimization (low), green = strong (a numbered action bullet with no issue).
Lines without an issue and without strong signals are 'neutral'. Coordinates are not used.
"""

from __future__ import annotations

import difflib
import re
from dataclasses import dataclass

from apps.analysis.scoring.lexicons import ACTION_VERBS, BULLET_MARKER, YEAR
from apps.analysis.scoring.model import Severity

STATUS_BY_SEVERITY = {
    Severity.CRITICAL: "high_priority",
    Severity.HIGH: "high_priority",
    Severity.MEDIUM: "needs_improvement",
    Severity.LOW: "optimization",
}
STATUS_RANK = ["high_priority", "needs_improvement", "optimization", "strong", "neutral"]
LINE_REF = re.compile(r"^text:line:(\d+)$")


@dataclass(frozen=True)
class IssueRef:
    issue_id: str
    severity: str
    message: str
    source_text: str
    evidence_ref: str


def _nonblank(text: str) -> list[str]:
    return [line.strip() for line in text.splitlines() if line.strip()]


def _is_strong(line: str) -> bool:
    if not BULLET_MARKER.match(line):
        return False
    body = BULLET_MARKER.sub("", line)
    words = re.findall(r"[A-Za-z]+", body)
    if not words or words[0].lower() not in ACTION_VERBS:
        return False
    return re.search(r"\d", YEAR.sub("", body)) is not None


def classify_lines(text: str, issues: list[IssueRef]) -> list[dict[str, object]]:
    lines = _nonblank(text)
    result: list[dict[str, object]] = []
    for number, line in enumerate(lines, start=1):
        matched = []
        for issue in issues:
            if issue.severity == Severity.PASSED:
                continue
            by_text = bool(issue.source_text) and issue.source_text.strip() in line
            ref = LINE_REF.match(issue.evidence_ref or "")
            by_ref = ref is not None and int(ref.group(1)) == number
            if by_text or by_ref:
                matched.append(issue)
        if matched:
            status = min(
                (STATUS_BY_SEVERITY.get(i.severity, "neutral") for i in matched),
                key=STATUS_RANK.index,
            )
        else:
            status = "strong" if _is_strong(line) else "neutral"
        result.append(
            {
                "line": number,
                "text": line,
                "status": status,
                "issue_ids": [i.issue_id for i in matched],
            }
        )
    return result


def compare_texts(old_text: str, new_text: str) -> list[dict[str, object]]:
    old = _nonblank(old_text)
    new = _nonblank(new_text)
    matcher = difflib.SequenceMatcher(None, old, new, autojunk=False)
    ops: list[dict[str, object]] = []
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        kind = {
            "equal": "unchanged",
            "insert": "added",
            "delete": "removed",
            "replace": "modified",
        }[tag]
        ops.append({"type": kind, "before": old[i1:i2], "after": new[j1:j2]})
    return ops


def compare_counts(ops: list[dict[str, object]]) -> dict[str, int]:
    """Number of lines in each category. A modified block counts its larger side once."""
    counts = {"added": 0, "removed": 0, "modified": 0, "unchanged": 0}
    for op in ops:
        before = list(op["before"])  # type: ignore[call-overload]
        after = list(op["after"])  # type: ignore[call-overload]
        kind = str(op["type"])
        if kind == "added":
            counts[kind] += len(after)
        elif kind == "removed":
            counts[kind] += len(before)
        elif kind == "modified":
            counts[kind] += max(len(before), len(after))
        else:
            counts[kind] += len(before)
    return counts

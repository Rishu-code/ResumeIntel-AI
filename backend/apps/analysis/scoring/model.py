"""Shared types for the scoring engine. Rules are pure functions over a ResumeDocument."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from apps.analysis.scoring.document import ResumeDocument

RUBRIC_VERSION = "1.0.0"
MODE_JOB = "job"
MODE_GENERAL = "general"

CATEGORIES: tuple[str, ...] = (
    "ats_compatibility",
    "skills",
    "experience",
    "keywords",
    "achievements",
    "formatting",
    "grammar",
    "completeness",
)

DISCLAIMER = (
    "ATS compatibility scores are estimates produced by ResumeIntel AI. They are not results "
    "from any employer's or applicant tracking system, and they do not predict whether a "
    "resume will be shortlisted."
)


class Severity:
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    PASSED = "passed"

    ALL = (CRITICAL, HIGH, MEDIUM, LOW, PASSED)
    RANK = {CRITICAL: 0, HIGH: 1, MEDIUM: 2, LOW: 3, PASSED: 4}
    PRIORITY = {CRITICAL: 1, HIGH: 2, MEDIUM: 3, LOW: 4}


@dataclass(frozen=True)
class Draft:
    """A finding a rule raises before the engine assigns it an ID and a score impact."""

    severity: str
    message: str
    explanation: str
    suggestion: str
    source_text: str = ""
    evidence_ref: str = ""
    section_kind: str = ""


@dataclass(frozen=True)
class Outcome:
    """`fraction` is the share of the rule's points earned (0 to 1). None means not applicable."""

    fraction: float | None
    drafts: tuple[Draft, ...] = ()
    na_reason: str = ""


@dataclass(frozen=True)
class JobContext:
    title: str
    terms: tuple[str, ...]
    required_skills: tuple[str, ...]
    optional_skills: tuple[str, ...]
    title_terms: tuple[str, ...] = ()


RuleFn = Callable[["ResumeDocument", JobContext | None], Outcome]


@dataclass(frozen=True)
class Rule:
    code: str
    category: str
    points: float
    modes: frozenset[str]
    title: str
    passed_message: str
    confidence: str
    fn: RuleFn = field(compare=False)


@dataclass
class Finding:
    issue_id: str
    confidence: str
    rule_code: str
    category: str
    severity: str
    message: str
    explanation: str
    suggestion: str
    source_text: str
    evidence_ref: str
    section_kind: str
    score_impact: float


def clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


def ratio_points(value: float, thresholds: tuple[tuple[float, float], ...]) -> float:
    """Return the fraction for the first (minimum, fraction) pair that `value` reaches."""
    for minimum, fraction in thresholds:
        if value >= minimum:
            return fraction
    return 0.0


RULES: list[Rule] = []
BOTH_MODES = frozenset({MODE_JOB, MODE_GENERAL})
JOB_ONLY = frozenset({MODE_JOB})


def rule(
    code: str,
    category: str,
    points: float,
    *,
    title: str,
    passed: str,
    modes: frozenset[str] = BOTH_MODES,
    confidence: str = "high",
) -> Callable[[RuleFn], RuleFn]:
    """Register a rule. Codes are unique; the registry refuses duplicates at import time."""

    def wrap(fn: RuleFn) -> RuleFn:
        if any(existing.code == code for existing in RULES):
            raise RuntimeError(f"Duplicate scoring rule code: {code}")
        if category not in CATEGORIES:
            raise RuntimeError(f"Unknown category for {code}: {category}")
        RULES.append(Rule(code, category, points, modes, title, passed, confidence, fn))
        return fn

    return wrap


def draft(
    severity: str,
    message: str,
    explanation: str,
    suggestion: str,
    *,
    source: str = "",
    ref: str = "",
    section: str = "",
) -> Draft:
    return Draft(
        severity=severity,
        message=message,
        explanation=explanation,
        suggestion=suggestion,
        source_text=source[:500],
        evidence_ref=ref,
        section_kind=section,
    )

"""Resume Evidence Checker (FR-902): checks each claim for scope, metric, timeframe and outcome.

A claim is a bullet in experience, projects or achievements. Each element is a fixed, explainable
rule. A flag always names the missing element and never proposes a number, date or outcome. Only
the user can supply one. Precision is measured on a labelled set in the tests.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from apps.analysis.scoring.lexicons import (
    MONTH_NAME_DATE,
    NUMERIC_DATE,
    OUTCOME_VERBS,
    YEAR,
)

ELEMENTS = ("scope", "metric", "timeframe", "outcome")
PERCENT = re.compile(r"%|\bpercent\b", re.IGNORECASE)
BARE_YEAR = re.compile(r"^\(?(?:19|20)\d{2}\)?[.,;:]?$")
TIMEFRAME = re.compile(
    r"\b(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|several|few)\s+"
    r"(?:day|week|month|quarter|year)s?\b|\b(?:quarter|since|during|over the past|q[1-4])\b",
    re.IGNORECASE,
)
OUTCOME_PHRASE = re.compile(
    r"\b(?:resulting in|so that|enabling|allowing|leading to|which (?:reduced|increased|"
    r"improved|cut|saved))\b",
    re.IGNORECASE,
)
SCOPE_MIN_WORDS = 6
SUGGESTIONS = {
    "scope": "Name the system, team or area this covered, if that is accurate.",
    "metric": "Add a measurable result only if you have one, such as a count or a percentage.",
    "timeframe": "Add the period this took place in, if that is accurate.",
    "outcome": "State what changed as a result, if that is accurate.",
}


@dataclass(frozen=True)
class BulletEvaluation:
    present: tuple[str, ...]
    missing: tuple[str, ...]

    @property
    def complete(self) -> bool:
        return not self.missing


def _has_metric(text: str) -> bool:
    """A figure: a percentage, or a number that is not a bare year (years are timeframes)."""
    if PERCENT.search(text):
        return True
    return any(
        any(ch.isdigit() for ch in token) and not BARE_YEAR.match(token) for token in text.split()
    )


def _has_timeframe(text: str) -> bool:
    return bool(
        YEAR.search(text)
        or MONTH_NAME_DATE.search(text)
        or NUMERIC_DATE.search(text)
        or TIMEFRAME.search(text)
    )


def _has_outcome(text: str) -> bool:
    words = {w.lower().strip(".,;:") for w in text.split()}
    return bool(words & OUTCOME_VERBS) or bool(OUTCOME_PHRASE.search(text))


def evaluate_bullet(text: str) -> BulletEvaluation:
    """Return which elements a bullet has and which it lacks. The text is never changed."""
    checks = {
        "scope": len(text.split()) >= SCOPE_MIN_WORDS,
        "metric": _has_metric(text),
        "timeframe": _has_timeframe(text),
        "outcome": _has_outcome(text),
    }
    present = tuple(name for name in ELEMENTS if checks[name])
    missing = tuple(name for name in ELEMENTS if not checks[name])
    return BulletEvaluation(present=present, missing=missing)


# Vocabulary used to look up knowledge sources for each element. Retrieval returns only what
# approved sources actually contain, so a missing source yields no citation rather than a guess.
ELEMENT_QUERIES = {
    "scope": "system team area scope responsibility",
    "metric": "measurable result count percentage figure",
    "timeframe": "period month year date duration",
    "outcome": "outcome result change effect impact",
}


def suggestion_for(element: str) -> str:
    return SUGGESTIONS[element]

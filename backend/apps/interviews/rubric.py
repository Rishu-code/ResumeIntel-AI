"""Answer rubric for mock interviews (RUBRIC_VERSION 1.0.0).

Four dimensions, each scored from 0 to 1 by fixed rules, then combined with fixed weights into a
0 to 10 score. Every point is explained by a stored breakdown and a message from a fixed list.

This is a practice estimate. It looks at structure, relevance, specifics and length in the text.
It does not judge the person, their accent, or their suitability for a job.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

RUBRIC_VERSION = "1.0.0"
DISCLAIMER = (
    "Practice estimate from fixed rules on the text of this answer. It is not an assessment of "
    "you, your accent or your suitability for a role."
)
WEIGHTS: dict[str, float] = {"structure": 0.4, "relevance": 0.25, "specifics": 0.2, "length": 0.15}
STRONG_AT = 0.75

_SITUATION = re.compile(
    r"\b(when|while|during|at my|at the|project|team|context|situation)\b", re.IGNORECASE
)
_TASK = re.compile(
    r"\b(needed to|had to|responsible for|my role|goal|task|objective|asked to)\b", re.IGNORECASE
)
_ACTION = re.compile(
    r"\b(i|we)\s+(\w+ed|wrote|built|led|ran|made|set up|took|added|cut|chose|did|got|kept|put|"
    r"sent|shipped)\b",
    re.IGNORECASE,
)
_RESULT = re.compile(
    r"\b(result|outcome|resulted|as a result|so that|led to|reduced|improved|increased|saved|"
    r"delivered|cut|grew|shipped)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-z][a-z0-9+#]{2,}")  # no "." so "service." matches "service"
_STOP = frozenset(
    "the and for with that this you your what how why did was are were have has had about "
    "from into when then than them they their there been being would could should will can "
    "describe tell time give example".split()
)

MESSAGES: dict[str, tuple[str, str]] = {
    "structure": (
        "You described a situation, your task, what you did and the result.",
        "Use a clear structure: set the situation, your task, what you did, and the result.",
    ),
    "relevance": (
        "Your answer addresses the key points of the question.",
        "Address the question directly. Several of its key terms are missing from your answer.",
    ),
    "specifics": (
        "You gave a number or a timeframe, which makes the answer concrete.",
        "Add a number, timeframe or scale so the result can be checked.",
    ),
    "length": (
        "The length suits a spoken answer.",
        "Adjust the length. Aim for roughly 60 to 220 words.",
    ),
}


@dataclass
class AnswerScore:
    score: int
    breakdown: dict[str, Any]
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)


def _structure(text: str) -> float:
    cues = [bool(p.search(text)) for p in (_SITUATION, _TASK, _ACTION, _RESULT)]
    return sum(cues) / 4


def _relevance(question: str, text: str) -> float:
    wanted = {w for w in _WORD.findall(question.lower()) if w not in _STOP}
    if not wanted:
        return 1.0
    answer_terms = set(_WORD.findall(text.lower()))
    overlap = len(wanted & answer_terms)
    return min(1.0, overlap / min(3, len(wanted)))


def _specifics(text: str) -> float:
    return 1.0 if re.search(r"\d|%", text) else 0.0


def _length(text: str) -> float:
    words = len(text.split())
    if words < 30:
        return 0.2
    if words < 60:
        return 0.6
    if words <= 220:
        return 1.0
    return 0.8


def score_answer(question: str, text: str) -> AnswerScore:
    values = {
        "structure": _structure(text),
        "relevance": _relevance(question, text),
        "specifics": _specifics(text),
        "length": _length(text),
    }
    total = sum(WEIGHTS[name] * value for name, value in values.items())
    strengths = [MESSAGES[n][0] for n, v in values.items() if v >= STRONG_AT]
    improvements = [MESSAGES[n][1] for n, v in values.items() if v < STRONG_AT]
    return AnswerScore(
        score=round(total * 10),
        breakdown={
            "dimensions": {name: round(value, 2) for name, value in values.items()},
            "weights": WEIGHTS,
        },
        strengths=strengths,
        improvements=improvements,
    )

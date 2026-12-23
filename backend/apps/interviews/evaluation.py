"""Answer evaluation for practice interviews (EVALUATION_VERSION 2.0.0).

Four dimensions, each from 0 to 1 by fixed rules:

- relevance: how many key terms of the question the answer uses.
- technical_coverage: which expected concepts for the question's skill the answer names. It checks
  coverage only. Fixed rules cannot tell whether a claim is correct, so this dimension never says
  an answer is right or wrong.
- completeness: situation, task, action and result cues, plus a number or timeframe.
- clarity: length band, sentence length and filler words. Text only: no voice or face signals.

Rubric profiles set the weights. A profile can give a dimension zero weight. A dimension that
cannot be measured for a question (no concept list for its skill) is left out and the remaining
weights are rescaled. The same text always gives the same score.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from apps.interviews.rubric import _length, _relevance, _specifics, _structure

EVALUATION_VERSION = "2.0.0"
DIMENSIONS = ("relevance", "technical_coverage", "completeness", "clarity")
DISCLAIMER = (
    "Practice estimate from fixed rules on the text of this answer. It is not a judgement of you, "
    "your voice, your accent, your honesty or your suitability for a role. Technical coverage "
    "names expected concepts; it does not check whether your claims are correct."
)

# Weights per profile. Each profile's weights sum to 1.
PROFILES: dict[str, dict[str, float]] = {
    "general": {
        "relevance": 0.35,
        "technical_coverage": 0.0,
        "completeness": 0.35,
        "clarity": 0.30,
    },
    "technical": {
        "relevance": 0.25,
        "technical_coverage": 0.40,
        "completeness": 0.20,
        "clarity": 0.15,
    },
    "behavioral": {
        "relevance": 0.25,
        "technical_coverage": 0.0,
        "completeness": 0.50,
        "clarity": 0.25,
    },
}
# Which profile each interview type uses. Change here to reconfigure the rubric per type.
PROFILE_FOR_TYPE: dict[str, str] = {
    "hr": "behavioral",
    "behavioral": "behavioral",
    "technical": "technical",
    "project": "technical",
    "fresher": "general",
    "role_specific": "technical",
}
STRONG_AT = 0.6
FOLLOW_UP_BELOW = 0.5

# Expected concepts per skill, kept short and conservative. Only skills listed here get a
# technical_coverage value. Matching is by whole word, case-insensitive.
CONCEPTS: dict[str, tuple[str, ...]] = {
    "python": ("function", "class", "exception", "test", "virtual environment"),
    "django": ("model", "view", "migration", "orm", "serializer"),
    "django rest framework": ("serializer", "viewset", "permission", "pagination"),
    "postgresql": ("index", "transaction", "query", "migration", "constraint"),
    "docker": ("image", "container", "volume", "compose"),
    "redis": ("cache", "key", "expiry", "ttl"),
    "celery": ("task", "worker", "retry", "queue"),
    "react": ("component", "state", "props", "hook"),
    "next.js": ("route", "server component", "render", "cache"),
    "typescript": ("type", "interface", "generic"),
    "javascript": ("function", "closure", "promise", "async"),
    "sql": ("join", "index", "query"),
    "git": ("branch", "commit", "merge", "rebase"),
    "kubernetes": ("pod", "deployment", "service", "cluster"),
    "scikit-learn": ("training", "validation", "overfitting", "feature"),
    "rest api": ("endpoint", "status code", "idempotent"),
    "linux": ("permission", "process", "shell"),
    "aws": ("instance", "bucket", "iam", "role"),
}

_FILLERS = ("um", "uh", "you know", "kind of", "sort of", "basically")
# Question words that carry no topic, so a follow-up never asks about "tell" or "about".
_QUESTION_STOP = frozenset(
    "tell time describe about would could should with that this your what when where which "
    "have from into them they their there been being give example walk through".split()
)
_SENTENCE_END = re.compile(r"[.!?]+")


@dataclass
class Evaluation:
    score: int
    dimensions: dict[str, float | None]
    weights: dict[str, float]
    profile: str
    strengths: list[str] = field(default_factory=list)
    improvements: list[str] = field(default_factory=list)
    concept_check: dict[str, Any] | None = None

    def breakdown(self) -> dict[str, Any]:
        return {
            "dimensions": self.dimensions,
            "weights": self.weights,
            "profile": self.profile,
            "evaluation_version": EVALUATION_VERSION,
            "concept_check": self.concept_check,
        }


MESSAGES: dict[str, tuple[str, str]] = {
    "relevance": (
        "Your answer uses the key terms of the question.",
        "Answer the question directly. Several of its key terms are missing from your answer.",
    ),
    "technical_coverage": (
        "Your answer names several of the concepts expected for this skill.",
        "Name more of the concepts expected for this skill, and say how you used them.",
    ),
    "completeness": (
        "Your answer covers the situation, your action and the result.",
        "Cover the situation, your task, your action and the result. Add a number or timeframe.",
    ),
    "clarity": (
        "The answer is easy to follow.",
        "Make the answer easier to follow: shorter sentences, fewer filler words, and a clear "
        "opening sentence.",
    ),
}


def _sentence_band(text: str) -> float:
    sentences = [s for s in _SENTENCE_END.split(text) if s.strip()]
    if not sentences:
        return 0.0
    average = len(text.split()) / len(sentences)
    if average <= 25:
        return 1.0
    if average <= 35:
        return 0.6
    return 0.3


def _filler_band(text: str) -> float:
    lowered = f" {' '.join(re.findall(r'[a-z]+', text.lower()))} "
    words = max(1, len(text.split()))
    hits = sum(lowered.count(f" {filler} ") for filler in _FILLERS)
    ratio = hits / words
    if ratio <= 0.02:
        return 1.0
    if ratio <= 0.05:
        return 0.6
    return 0.3


def _clarity(text: str) -> float:
    return (_length(text) + _sentence_band(text) + _filler_band(text)) / 3


def _technical(skill: str | None, text: str) -> tuple[float | None, dict[str, Any] | None]:
    if not skill or skill not in CONCEPTS:
        return None, None
    expected = CONCEPTS[skill]
    lowered = text.lower()
    mentioned = [c for c in expected if re.search(rf"\b{re.escape(c)}\b", lowered)]
    missing = [c for c in expected if c not in mentioned]
    value = len(mentioned) / len(expected)
    return round(value, 2), {
        "skill": skill,
        "expected": list(expected),
        "mentioned": mentioned,
        "not_mentioned": missing,
        "note": "Coverage check only. It does not verify that any claim is correct.",
    }


def evaluate_answer(
    question: str,
    text: str,
    *,
    profile: str = "general",
    skill: str | None = None,
) -> Evaluation:
    if profile not in PROFILES:
        raise ValueError(f"unknown rubric profile: {profile}")
    technical, concept_check = _technical(skill, text)
    values: dict[str, float | None] = {
        "relevance": round(_relevance(question, text), 2),
        "technical_coverage": technical,
        "completeness": round(0.7 * _structure(text) + 0.3 * _specifics(text), 2),
        "clarity": round(_clarity(text), 2),
    }
    applicable = {
        name: weight
        for name, weight in PROFILES[profile].items()
        if weight > 0 and values[name] is not None
    }
    total_weight = sum(applicable.values())
    weights = {name: round(w / total_weight, 3) for name, w in applicable.items()}
    weighted = sum(weights[name] * values[name] for name in weights)  # type: ignore[operator]
    strengths = [
        MESSAGES[n][0] for n in weights if values[n] is not None and values[n] >= STRONG_AT
    ]
    improvements = [
        MESSAGES[n][1] for n in weights if values[n] is not None and values[n] < STRONG_AT
    ]
    return Evaluation(
        score=round(weighted * 10),
        dimensions=values,
        weights=weights,
        profile=profile,
        strengths=strengths,
        improvements=improvements,
        concept_check=concept_check,
    )


def weakest_dimension(dimensions: dict[str, float | None]) -> str | None:
    known = {k: v for k, v in dimensions.items() if v is not None}
    if not known:
        return None
    return min(known, key=lambda k: known[k])


def improved_outline(question: str, text: str, dimensions: dict[str, float | None]) -> list[str]:
    """A structure to fill in, built from the user's own sentences. No facts are added."""
    sentences = [s.strip() for s in _SENTENCE_END.split(text) if s.strip()]
    outline = [f"Open with a direct answer to: {question.strip()}"]
    if sentences:
        longest = max(sentences, key=len)
        outline.append(f'Keep the clearest part of your answer: "{longest[:160]}"')
    outline.append("Situation: [one sentence on the context you worked in]")
    outline.append("Your action: [the steps you personally took]")
    if (dimensions.get("completeness") or 0) < STRONG_AT:
        outline.append("Result: [the outcome, with a number or timeframe you can verify]")
    return outline


def follow_up_text(
    *,
    question: str,
    dimensions: dict[str, float | None],
    concept_check: dict[str, Any] | None,
    answer_text: str,
    earlier_weak: list[str],
) -> str | None:
    """A follow-up question chosen from the weakest dimension. Uses the question, the answer and
    the user's earlier weak areas only. Returns None when the answer was strong enough."""
    weakest = weakest_dimension(dimensions)
    if weakest is None or (dimensions[weakest] or 0) >= FOLLOW_UP_BELOW:
        return None
    repeated = " This has also been a gap in your earlier answers." if earlier_weak else ""
    if weakest == "technical_coverage" and concept_check and concept_check["not_mentioned"]:
        concept = concept_check["not_mentioned"][0]
        return (
            f"Your answer did not mention {concept} for {concept_check['skill']}. "
            f"How would you use {concept} in practice, and what would it change?{repeated}"
        )
    if weakest == "relevance":
        answer_words = set(re.findall(r"[a-z][a-z0-9+#]*", answer_text.lower()))
        wanted = [
            w
            for w in dict.fromkeys(re.findall(r"[a-z][a-z0-9+#]{3,}", question.lower()))
            if w not in _QUESTION_STOP and w not in answer_words
        ][:3]
        if wanted:
            return (
                "Your answer did not address "
                f"{', '.join(wanted)}. Please answer that part of the question directly.{repeated}"
            )
    if weakest == "completeness":
        return (
            "Your answer did not yet say what you did or what changed. What was your specific "
            f"action, and what measurable result followed?{repeated}"
        )
    if weakest == "clarity":
        return (
            "Please answer again in two or three clear sentences first, then add the details."
            f"{repeated}"
        )
    return None

"""Rewriter: proposes wording changes for flagged bullets. It never adds facts.

The default rewriter is rule-based: it removes first-person openers, replaces a few weak lead-ins
with fixed verbs, and adds a placeholder when a bullet has no number. The placeholder asks the user
for a real result. It does not invent one. An optional proposer (for example a Gemini model) can
be supplied; its output always goes through the critic before it is shown.
"""

from __future__ import annotations

import re
from collections.abc import Callable

Proposer = Callable[[str], str]

PLACEHOLDER = " [add a measurable result, only if it is accurate]"
FIRST_PERSON = re.compile(r"^(?:i|my|we|our)\s+", re.IGNORECASE)
LEAD_INS: tuple[tuple[str, str], ...] = (
    ("responsible for", "Handled"),
    ("helped to", "Supported"),
    ("helped with", "Supported"),
    ("assisted with", "Supported"),
    ("assisted in", "Supported"),
    ("worked on", "Contributed to"),
)
BULLET_PREFIX = re.compile(r"^[-*\u2022\u25aa\u25e6]\s*")
HAS_DIGIT = re.compile(r"\d")


def rewrite_bullet(text: str) -> str | None:
    """Rule-based rewrite of one bullet. Returns None when there is nothing to suggest."""
    body = BULLET_PREFIX.sub("", text.strip()).strip()
    if not body:
        return None
    out = FIRST_PERSON.sub("", body)
    lowered = out.lower()
    for lead, verb in LEAD_INS:
        if lowered.startswith(lead + " "):
            out = verb + out[len(lead) :]
            break
    if out != body:
        out = out[0].upper() + out[1:]
    if not HAS_DIGIT.search(out):
        out = out.rstrip(".") + PLACEHOLDER
    elif out == body:
        return None
    return out


def llm_proposer(chat_model: object) -> Proposer:
    """Wrap a LangChain chat model as a proposer. The prompt forbids new facts.

    The critic still checks every output.
    """

    def propose(bullet: str) -> str:
        prompt = (
            "Rewrite this resume bullet so it is clearer and stronger. "
            "Do not add any number, "
            "employer, tool, skill, date or achievement that is not already in the bullet. "
            "Return only the rewritten bullet.\n\nBullet: " + bullet
        )
        response = chat_model.invoke(prompt)  # type: ignore[attr-defined]
        return str(getattr(response, "content", response)).strip()

    return propose

"""Critic: checks a proposed rewrite against the bullet it came from (FR-501 / FR-906).

A rewrite is rejected when it adds a number, a skill or tool, or a protected characteristic that
is not in the original. A new capitalised name needs the user's confirmation. The checks are
deterministic and never call a model.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from apps.jobs.matching.taxonomy import find_skills

NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?%?")
PROTECTED = re.compile(
    r"\b(age|aged|years old|gender|male|female|married|single|pregnan\w*|religio\w*|"
    r"nationality|ethnic\w*|race|racial|disabilit\w*|sexual orientation|marital)\b",
    re.IGNORECASE,
)
CAPITALISED = re.compile(r"\b[A-Z][A-Za-z]+\b")
PLACEHOLDER_MARK = "[add a measurable result"
MAX_GROWTH = 2.0
MAX_EXTRA_CHARS = 40

ACCEPTED = "accepted"
NEEDS_CONFIRMATION = "needs_confirmation"
REJECTED = "rejected"


@dataclass(frozen=True)
class Verdict:
    status: str
    reasons: tuple[str, ...]
    new_numbers: tuple[str, ...] = ()
    new_skills: tuple[str, ...] = ()
    new_names: tuple[str, ...] = ()


def _numbers(text: str) -> set[str]:
    return {m.replace(",", "") for m in NUMBER.findall(text)}


def check(original: str, proposal: str) -> Verdict:
    """Return the critic's verdict for one proposed rewrite of one bullet."""
    rejects: list[str] = []
    confirm: list[str] = []

    new_numbers = tuple(sorted(_numbers(proposal) - _numbers(original)))
    if new_numbers:
        rejects.append("introduces_number")

    new_skills = tuple(sorted(set(find_skills(proposal)) - set(find_skills(original))))
    if new_skills:
        rejects.append("introduces_skill")

    original_words = {w.lower() for w in re.findall(r"[A-Za-z][A-Za-z+#.]*", original)}
    new_names: list[str] = []
    for match in CAPITALISED.finditer(proposal):
        if match.start() == 0:
            continue  # the first word of a bullet is capitalised as a matter of style
        word = match.group(0)
        if word.lower() not in original_words and word not in new_names:
            new_names.append(word)
    if new_names:
        confirm.append("introduces_name")

    if PROTECTED.search(proposal) and not PROTECTED.search(original):
        rejects.append("protected_characteristic")

    if len(proposal) > MAX_GROWTH * len(original) + MAX_EXTRA_CHARS:
        rejects.append("too_long")

    if PLACEHOLDER_MARK in proposal:
        confirm.append("placeholder")

    if rejects:
        status = REJECTED
        reasons = tuple(rejects + confirm)
    elif confirm:
        status = NEEDS_CONFIRMATION
        reasons = tuple(confirm)
    else:
        status = ACCEPTED
        reasons = ()
    return Verdict(
        status=status,
        reasons=reasons,
        new_numbers=new_numbers,
        new_skills=new_skills,
        new_names=tuple(new_names),
    )

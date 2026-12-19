"""All registered rules. Importing the rule modules registers them; order here is the report

order."""

from __future__ import annotations

from apps.analysis.scoring import rules_ats, rules_content, rules_language  # noqa: F401
from apps.analysis.scoring.model import CATEGORIES, MODE_GENERAL, MODE_JOB, RULES, Rule


def all_rules() -> list[Rule]:
    return list(RULES)


def rules_for(mode: str) -> list[Rule]:
    return [r for r in RULES if mode in r.modes]


__all__ = ["CATEGORIES", "MODE_GENERAL", "MODE_JOB", "all_rules", "rules_for"]

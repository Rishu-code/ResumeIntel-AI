"""Category weights and rule switches. Defaults are the published rubric; overrides come from

settings."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

from django.conf import settings

from apps.analysis.scoring.model import CATEGORIES, MODE_GENERAL, MODE_JOB

DEFAULT_WEIGHTS: Mapping[str, Mapping[str, float]] = MappingProxyType(
    {
        MODE_JOB: MappingProxyType(
            {
                "ats_compatibility": 20,
                "skills": 20,
                "experience": 15,
                "keywords": 15,
                "achievements": 10,
                "formatting": 10,
                "grammar": 5,
                "completeness": 5,
            }
        ),
        MODE_GENERAL: MappingProxyType(
            {
                "ats_compatibility": 20,
                "skills": 20,
                "experience": 20,
                "keywords": 0,
                "achievements": 15,
                "formatting": 10,
                "grammar": 10,
                "completeness": 5,
            }
        ),
    }
)


class ScoringConfigError(ValueError):
    pass


@dataclass(frozen=True)
class ScoringConfig:
    weights: Mapping[str, Mapping[str, float]] = field(default_factory=lambda: DEFAULT_WEIGHTS)
    disabled_rules: frozenset[str] = frozenset()

    def __post_init__(self) -> None:
        for mode in (MODE_JOB, MODE_GENERAL):
            if mode not in self.weights:
                raise ScoringConfigError(f"Missing weights for mode '{mode}'.")
            weights = self.weights[mode]
            unknown = set(weights) - set(CATEGORIES)
            if unknown:
                raise ScoringConfigError(f"Unknown categories in '{mode}': {sorted(unknown)}.")
            if any(value < 0 for value in weights.values()):
                raise ScoringConfigError(f"Weights in '{mode}' must not be negative.")
            total = sum(weights.values())
            if abs(total - 100) > 1e-9:
                raise ScoringConfigError(f"Weights in '{mode}' must sum to 100, got {total}.")

    @classmethod
    def from_settings(cls) -> ScoringConfig:
        """Read optional overrides from settings.RESUME_SCORING: {"weights": {...},

        "disabled_rules": [...]}."""
        overrides: dict[str, Any] = getattr(settings, "RESUME_SCORING", None) or {}
        weights: dict[str, Mapping[str, float]] = dict(DEFAULT_WEIGHTS)
        for mode, values in (overrides.get("weights") or {}).items():
            merged = dict(DEFAULT_WEIGHTS[mode])
            merged.update(values)
            weights[mode] = merged
        return cls(
            weights=weights,
            disabled_rules=frozenset(overrides.get("disabled_rules", ())),
        )

"""Combines rule outcomes into scores. Pure functions: no database access, no LLM, no randomness.

Scoring math (per category c, rule r with points p_r and fraction f_r in [0, 1]):
    possible_c = sum p_r over rules that returned a fraction (not-applicable rules are excluded)
    earned_c   = sum p_r * f_r
    score_c    = 100 * earned_c / possible_c                       (None when possible_c = 0)
    overall    = sum(w_c * score_c) / sum(w_c) over categories with weight > 0 and a score
    confidence = 100 * sum(w_c * possible_c / possible_all_c) / sum(w_c)   (rubric coverage)
A rule's impact on the overall score is (w_c / W) * 100 * p_r * (1 - f_r) / possible_c, so the
impacts of all rules sum to 100 - overall (before rounding).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from apps.analysis.scoring.config import ScoringConfig
from apps.analysis.scoring.document import ResumeDocument
from apps.analysis.scoring.model import (
    CATEGORIES,
    DISCLAIMER,
    MODE_GENERAL,
    MODE_JOB,
    RUBRIC_VERSION,
    Finding,
    JobContext,
    Outcome,
    Rule,
    Severity,
)
from apps.analysis.scoring.registry import rules_for

MACHINE_READABLE_RULE = "ats.machine_readable_text"
NOT_EVALUATED = [
    "Spelling: no dictionary is bundled, so misspellings are not detected.",
    "Graphics and images: not visible in extracted text, so not detected.",
    "Scanned-page layout: OCR is disabled, so scanned pages produce no text.",
    "Semantic similarity: embeddings are not used; job relevance is keyword and skill based.",
    "Broken professional links: links are not fetched, so they are not checked.",
]
PROTECTED_EXCLUDED = [
    "Name, photograph, age, gender, nationality, religion, marital status and other personal "
    "characteristics are not read or scored by any rule.",
]


def _round_half_up(value: float) -> int:
    return math.floor(value + 0.5)


def confidence_band(confidence: int) -> str:
    if confidence >= 80:
        return "high"
    if confidence >= 50:
        return "medium"
    return "low"


@dataclass
class CategoryResult:
    category: str
    weight: float
    score: float | None
    earned: float
    possible: float
    rules_total: int
    rules_evaluated: int

    def as_dict(self) -> dict[str, Any]:
        return {
            "score": None if self.score is None else round(self.score, 1),
            "weight": self.weight,
            "earned_points": round(self.earned, 2),
            "possible_points": round(self.possible, 2),
            "rules_total": self.rules_total,
            "rules_evaluated": self.rules_evaluated,
        }


@dataclass
class ScoringReport:
    mode: str
    overall: int
    overall_precise: float
    confidence: int
    categories: dict[str, CategoryResult]
    findings: list[Finding]
    methodology: dict[str, Any]
    recommendations: list[dict[str, Any]] = field(default_factory=list)

    @property
    def issues(self) -> list[Finding]:
        return [f for f in self.findings if f.severity != Severity.PASSED]

    @property
    def passed_checks(self) -> list[Finding]:
        return [f for f in self.findings if f.severity == Severity.PASSED]


def _outcome_for(rule: Rule, doc: ResumeDocument, job: JobContext | None) -> Outcome:
    if doc.is_empty and rule.code != MACHINE_READABLE_RULE:
        return Outcome(None, na_reason="No extractable text.")
    outcome = rule.fn(doc, job)
    if outcome.fraction is not None and not 0.0 <= outcome.fraction <= 1.0:
        raise ValueError(f"Rule {rule.code} returned fraction {outcome.fraction}")
    return outcome


def score_document(
    doc: ResumeDocument,
    *,
    job: JobContext | None = None,
    config: ScoringConfig | None = None,
    extraction_confidence: float | None = None,
) -> ScoringReport:
    config = config or ScoringConfig()
    mode = MODE_JOB if job is not None else MODE_GENERAL
    weights = config.weights[mode]
    rules = [r for r in rules_for(mode) if r.code not in config.disabled_rules]
    outcomes = {r.code: _outcome_for(r, doc, job) for r in rules}

    categories: dict[str, CategoryResult] = {}
    for category in CATEGORIES:
        in_category = [r for r in rules if r.category == category]
        applicable = [r for r in in_category if outcomes[r.code].fraction is not None]
        possible = sum(r.points for r in applicable)
        earned = sum(r.points * outcomes[r.code].fraction for r in applicable)  # type: ignore[operator]
        categories[category] = CategoryResult(
            category=category,
            weight=weights.get(category, 0),
            score=100 * earned / possible if possible else None,
            earned=earned,
            possible=possible,
            rules_total=len(in_category),
            rules_evaluated=len(applicable),
        )

    eligible = [c for c in categories.values() if c.weight > 0 and c.score is not None]
    total_weight = sum(c.weight for c in eligible)
    overall_precise = (
        sum(c.weight * c.score for c in eligible) / total_weight if total_weight else 0.0
    )  # type: ignore[operator]
    overall = _round_half_up(overall_precise)

    rubric_weight = sum(weights.get(c, 0) for c in CATEGORIES)
    coverage_sum = 0.0
    for category, result in categories.items():
        if result.weight <= 0:
            continue
        all_points = sum(r.points for r in rules if r.category == category)
        coverage_sum += result.weight * (result.possible / all_points if all_points else 0.0)
    confidence = _round_half_up(100 * coverage_sum / rubric_weight) if rubric_weight else 0

    findings = _build_findings(rules, outcomes, categories, total_weight)
    recommendations = _recommendations(findings, rules)

    methodology: dict[str, Any] = {
        "rubric_version": RUBRIC_VERSION,
        "mode": mode,
        "weights": {c: weights.get(c, 0) for c in CATEGORIES},
        "eligible_categories": [c.category for c in eligible],
        "overall_formula": "sum(weight * category_score) / sum(weight) over evaluated categories",
        "confidence": confidence,
        "confidence_band": confidence_band(confidence),
        "confidence_formula": "weighted share of rubric points that could be evaluated",
        "rules_total": len(rules),
        "rules_evaluated": sum(1 for r in rules if outcomes[r.code].fraction is not None),
        "disabled_rules": sorted(config.disabled_rules),
        "llm_used": False,
        "not_evaluated": NOT_EVALUATED,
        "protected_characteristics": PROTECTED_EXCLUDED,
        "extraction_confidence": extraction_confidence,
        "disclaimer": DISCLAIMER,
    }
    return ScoringReport(
        mode=mode,
        overall=overall,
        overall_precise=round(overall_precise, 2),
        confidence=confidence,
        categories=categories,
        findings=findings,
        methodology=methodology,
        recommendations=recommendations,
    )


def _build_findings(
    rules: list[Rule],
    outcomes: dict[str, Outcome],
    categories: dict[str, CategoryResult],
    total_weight: float,
) -> list[Finding]:
    """One finding per draft, one passed entry per fully met rule, numbered ISS-001 upward."""
    findings: list[Finding] = []
    for rule in rules:
        outcome = outcomes[rule.code]
        if outcome.fraction is None:
            continue
        result = categories[rule.category]
        impact = 0.0
        if result.weight > 0 and result.possible > 0 and total_weight > 0:
            impact = (
                (result.weight / total_weight)
                * 100
                * rule.points
                * (1 - outcome.fraction)
                / result.possible
            )
        seq = len(findings) + 1
        if not outcome.drafts:
            if outcome.fraction >= 1.0:
                findings.append(
                    _finding(
                        seq, rule, Severity.PASSED, rule.passed_message, "", "", "", "", "", 0.0
                    )
                )
            else:
                findings.append(
                    _finding(
                        seq,
                        rule,
                        Severity.LOW,
                        f"{rule.title}: partly met",
                        "The rule earned part of its points without a specific item to report.",
                        "Review this check in the scoring methodology.",
                        "",
                        "",
                        "",
                        round(impact, 2),
                    )
                )
            continue
        share = round(impact / len(outcome.drafts), 2)
        for item in outcome.drafts:
            seq = len(findings) + 1
            findings.append(
                _finding(
                    seq,
                    rule,
                    item.severity,
                    item.message,
                    item.explanation,
                    item.suggestion,
                    item.source_text,
                    item.evidence_ref,
                    item.section_kind,
                    share,
                )
            )
    return findings


def _finding(
    seq: int,
    rule: Rule,
    severity: str,
    message: str,
    explanation: str,
    suggestion: str,
    source_text: str,
    evidence_ref: str,
    section_kind: str,
    score_impact: float,
) -> Finding:
    return Finding(
        issue_id=f"ISS-{seq:03d}",
        confidence=rule.confidence,
        rule_code=rule.code,
        category=rule.category,
        severity=severity,
        message=message,
        explanation=explanation,
        suggestion=suggestion,
        source_text=source_text,
        evidence_ref=evidence_ref,
        section_kind=section_kind,
        score_impact=score_impact,
    )


def _recommendations(findings: list[Finding], rules: list[Rule]) -> list[dict[str, Any]]:
    titles = {r.code: r.title for r in rules}
    grouped: dict[str, list[Finding]] = {}
    for finding in findings:
        if finding.severity != Severity.PASSED:
            grouped.setdefault(finding.rule_code, []).append(finding)
    recommendations = []
    for code, items in grouped.items():
        priority = min(Severity.PRIORITY[f.severity] for f in items)
        impact = round(sum(f.score_impact for f in items), 2)
        recommendations.append(
            {
                "rule_code": code,
                "priority": priority,
                "title": titles.get(code, code),
                "body": f"{items[0].suggestion} ({len(items)} item(s); estimated impact {impact} "
                "points.)",
                "issue_ids": [f.issue_id for f in items],
                "score_impact": impact,
            }
        )
    recommendations.sort(key=lambda r: (r["priority"], -r["score_impact"], r["rule_code"]))
    return recommendations

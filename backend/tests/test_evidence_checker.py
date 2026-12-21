"""Evidence checker (FR-902): labelled-set precision, explanations, and no invented content.

The labels below were written by hand from the rule definitions in apps/analysis/evidence.py:
scope = at least 6 words, metric = a digit or a percent, timeframe = a year, month, date or a
count of days/weeks/months/years, outcome = an outcome verb or phrase. This measures agreement
with those labels. It is not an independent accuracy study.
"""

from __future__ import annotations

import re
from typing import Any

from apps.analysis.evidence import ELEMENTS, evaluate_bullet, suggestion_for
from apps.analysis.scoring.document import build_document

# (bullet, elements that are truly missing)
LABELLED: list[tuple[str, tuple[str, ...]]] = [
    ("Built payment APIs that reduced checkout failures by 25% in 2023 for 3 million users", ()),
    (
        "Led migration of reporting jobs from cron to Celery, cutting nightly runtime from 4 hours to 40 minutes over six months",  # noqa: E501
        (),
    ),
    ("Improved search relevance by 15% in Q2 2022 across the product catalogue", ()),
    (
        "Reduced average API latency from 900 ms to 220 ms after introducing a Redis cache in 2023",
        (),
    ),
    ("Created dashboards that saved the operations team 10 hours per week in 2023", ()),
    ("Launched a self-serve onboarding flow resulting in 30% higher activation in 2024", ()),
    ("Worked on the checkout redesign which increased conversion by 8% in March 2023", ()),
    ("Scaled the ingestion service to 12000 events per second, cutting cost by 30% in 2024", ()),
    ("Cut build times by 40% over six months by parallelising test suites", ()),
    ("Cut hosting spend for the analytics cluster by 18% in 2024", ()),
    ("Reduced invoice processing errors by 60% within two quarters", ()),
    ("Responsible for on-call support", ("scope", "metric", "timeframe", "outcome")),
    (
        "Maintained the internal billing service used by the finance team",
        ("metric", "timeframe", "outcome"),
    ),
    ("Designed a REST API for partner integrations used by 40 clients in 2021", ("outcome",)),
    ("Wrote unit tests for the login flow", ("metric", "timeframe", "outcome")),
    ("Helped with the database migration over several months", ("metric", "outcome")),
    ("Managed a team of 5 engineers delivering the mobile release in 2022", ("outcome",)),
    ("Assisted with data cleaning for the analytics project", ("metric", "timeframe", "outcome")),
    ("Documented the deployment process for the platform team", ("metric", "timeframe", "outcome")),
    (
        "Introduced code review checklists which improved release quality for the team",
        ("metric", "timeframe"),
    ),
    ("Optimised SQL queries for the reporting service in 2022", ("metric", "outcome")),
    ("Set up CI pipelines for three microservices in 2021", ("metric", "outcome")),
    ("Reviewed pull requests for junior engineers", ("metric", "timeframe", "outcome")),
    ("Handled customer escalations for enterprise accounts", ("metric", "timeframe", "outcome")),
    ("Built a Django admin panel for internal support staff", ("metric", "timeframe", "outcome")),
    (
        "Coordinated the vendor onboarding process across three regions in 2022",
        ("metric", "outcome"),
    ),
    ("Developed automated tests for the billing module", ("metric", "timeframe", "outcome")),
    ("Supported the release process for the mobile app", ("metric", "timeframe", "outcome")),
    ("Tuned PostgreSQL indexes for the orders table", ("metric", "timeframe", "outcome")),
    ("Ran weekly retrospectives for the delivery team over the last year", ("metric", "outcome")),
    ("Presented quarterly results to the leadership group in Q3 2023", ("metric", "outcome")),
    ("Mentored two interns on backend testing during summer 2022", ("metric", "outcome")),
    ("Drafted the incident runbook for the payments team", ("metric", "timeframe", "outcome")),
    ("Ran load tests on the checkout API before the 2023 holiday season", ("metric", "outcome")),
    ("Owned the release calendar for the product group", ("metric", "timeframe", "outcome")),
    ("Implemented role-based access control for the admin console in 2022", ("metric", "outcome")),
    ("Analysed customer churn data for the retention team over 12 months", ("outcome",)),
    ("Built a Kafka consumer that processed 5 million events daily for 2 years", ("outcome",)),
    ("Pair programmed with the QA lead on regression suites", ("metric", "timeframe", "outcome")),
    ("Migrated 14 legacy services to Docker in 2023, reducing deploy failures", ()),
]


def _flag_quality() -> tuple[int, int, int]:
    """(true flags, false flags, missed elements) over the labelled set."""
    true_flags = false_flags = missed = 0
    for text, truth in LABELLED:
        predicted = set(evaluate_bullet(text).missing)
        truth_set = set(truth)
        true_flags += len(predicted & truth_set)
        false_flags += len(predicted - truth_set)
        missed += len(truth_set - predicted)
    return true_flags, false_flags, missed


def test_labelled_set_has_forty_claims_and_both_kinds_of_bullet() -> None:
    assert len(LABELLED) == 40
    assert any(not truth for _, truth in LABELLED)
    assert any(truth for _, truth in LABELLED)


def test_flag_precision_meets_the_0_8_bar_on_the_labelled_set() -> None:
    true_flags, false_flags, _ = _flag_quality()
    precision = true_flags / (true_flags + false_flags)
    assert precision >= 0.8, f"precision {precision:.2f} (true {true_flags}, false {false_flags})"


def test_every_flag_names_a_missing_element_and_a_suggestion() -> None:
    for text, _ in LABELLED:
        evaluation = evaluate_bullet(text)
        for element in evaluation.missing:
            assert element in ELEMENTS
            assert suggestion_for(element)


def test_suggestions_never_contain_a_figure_or_an_invented_outcome() -> None:
    for element in ELEMENTS:
        assert not re.search(r"\d", suggestion_for(element))
        assert "if" in suggestion_for(element).lower() or "only" in suggestion_for(element).lower()


def test_complete_bullets_produce_no_flags() -> None:
    evaluation = evaluate_bullet(
        "Built payment APIs that reduced checkout failures by 25% in 2023 for 3 million users"
    )
    assert evaluation.complete
    assert set(evaluation.present) == set(ELEMENTS)


def test_document_bullets_are_the_claims_checked_by_the_endpoint_logic() -> None:
    text = "Experience\n- Wrote unit tests for the login flow\nSkills\n- Python\n"
    doc = build_document(text)
    claims: list[Any] = [b.text for b in doc.bullets(("experience", "projects", "achievements"))]
    assert claims == ["Wrote unit tests for the login flow"]


# ---------- version numbers are not measurable results (browser check regression) ----------


def test_a_version_number_is_not_counted_as_a_metric() -> None:
    text = "Led migration of the reporting service to Python 3.12 for the data platform team"
    assert "metric" in evaluate_bullet(text).missing


def test_a_real_figure_next_to_a_technology_still_counts() -> None:
    text = "Cut Python build times by 40% over six months for the data platform team"
    assert "metric" not in evaluate_bullet(text).missing
    count = "Served 3 million requests per day on Node 20 for the payments team"
    assert "metric" not in evaluate_bullet(count).missing


def test_a_bare_decimal_without_a_technology_is_still_a_figure() -> None:
    text = "Reduced average response time by 2.5 seconds for the checkout service"
    assert "metric" not in evaluate_bullet(text).missing

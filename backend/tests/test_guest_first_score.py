"""FR-702 anonymous first score: a limited result from the scoring engine, no submitted text stored
in the result, and the locked features listed."""

from __future__ import annotations

from rest_framework.test import APIClient

from apps.analysis.guest import GUEST_RESULT_VERSION, guest_result
from apps.analysis.models import GuestAnalysis

API = "/api/v1"
import pytest  # noqa: E402

pytestmark = pytest.mark.django_db

RESUME = (
    "Jane Example\nExperience\n- Responsible for building internal APIs\n"
    "- Worked on the billing service\nSkills\nPython, Django\n"
)
DISTINCTIVE = "Responsible for building internal APIs"


def test_the_limited_result_has_an_estimate_and_top_issues_only() -> None:
    result = guest_result(RESUME)
    assert result["version"] == GUEST_RESULT_VERSION
    assert isinstance(result["overall"], int) and 0 <= result["overall"] <= 100
    assert result["issue_count"] >= len(result["top_issues"])
    assert len(result["top_issues"]) <= 2
    assert "Full list of issues with the lines they refer to" in result["locked"]
    assert "estimate" in result["disclaimer"]


def test_the_stored_result_never_contains_the_submitted_text() -> None:
    result = guest_result(RESUME)
    rendered = repr(result)
    assert DISTINCTIVE not in rendered
    assert "Jane Example" not in rendered


def test_submission_stores_the_result_and_the_api_returns_it(anon_client: APIClient) -> None:
    created = anon_client.post("/api/v1/guest/analyses/", {"resume_text": RESUME}, format="json")
    assert created.status_code == 201
    data = created.json()["data"]
    assert data["status"] == "completed"
    assert data["result"]["overall"] is not None
    stored = GuestAnalysis.objects.get(pk=data["id"])
    assert DISTINCTIVE not in repr(stored.result)
    assert (
        stored.resume_text == RESUME.strip()
    )  # the trimmed text itself is kept only until retention ends


def test_a_scoring_failure_marks_the_analysis_failed_and_records_only_the_error_class(
    monkeypatch: pytest.MonkeyPatch, anon_client: APIClient
) -> None:
    import apps.analysis.guest as guest

    def boom(text: str) -> dict[str, object]:
        raise ValueError(f"bad input {text}")

    monkeypatch.setattr(guest, "guest_result", boom)
    created = anon_client.post("/api/v1/guest/analyses/", {"resume_text": RESUME}, format="json")
    assert created.status_code == 201
    row = GuestAnalysis.objects.get(pk=created.json()["data"]["id"])
    assert row.status == "failed"
    assert row.result == {"error": "ValueError"}
    assert DISTINCTIVE not in repr(row.result)

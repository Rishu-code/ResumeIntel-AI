"""Optimizer (FR-501 to FR-503): decisions, critic gate, new version, compare, export, ownership."""

from __future__ import annotations

import io
from typing import Any

import pytest
from docx import Document
from rest_framework.test import APIClient

from apps.optimizer.models import OptimizationRun, OptimizationSuggestion
from apps.optimizer.services import create_run, decide, replace_lines
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"
pytestmark = pytest.mark.django_db

TEXT = (
    "Jane Example\n"
    "Experience\n"
    "- Responsible for building internal APIs\n"
    "- Worked on the billing service\n"
    "Skills\n"
    "Python\n"
)
WEAK = "Responsible for building internal APIs"
PLACEHOLDER = "Handled building internal APIs [add a measurable result, only if it is accurate]"
WORKED = "Worked on the billing service"
CONTRIBUTED = "Contributed to the billing service"


def _suggestion(original: str, proposed: str, status: str, reasons: list[str]) -> dict[str, Any]:
    return {
        "original": original,
        "proposed": proposed,
        "status": status,
        "reasons": reasons,
        "origin": "rule",
        "issue_ids": ["ISS-001"],
        "new_numbers": [],
        "new_skills": [],
        "new_names": [],
    }


def _fake_pipeline(**_: Any) -> dict[str, Any]:
    return {
        "status": "completed",
        "errors": [],
        "steps": ["parse", "ats", "rewrite", "critic", "finalize"],
        "ats": {},
        "match": None,
        "suggestions": [
            _suggestion(WEAK, PLACEHOLDER, "needs_confirmation", ["placeholder"]),
            _suggestion(WORKED, CONTRIBUTED, "accepted", []),
        ],
        "rejected": [],
        "methodology": {"pipeline_version": "1.0.0", "llm_used": False},
        "disclaimer": "test",
    }


@pytest.fixture
def version(resume_a: Resume, user_a: Any) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=TEXT,
        created_by=user_a,
    )


@pytest.fixture
def run(version: ResumeVersion, user_a: Any) -> OptimizationRun:
    return create_run(owner=user_a, resume_version=version, pipeline=_fake_pipeline)


def _by_original(run: OptimizationRun, original: str) -> OptimizationSuggestion:
    return run.suggestions.get(original_text=original)


def test_run_stores_suggestions_as_pending_in_order(run: OptimizationRun) -> None:
    assert run.status == OptimizationRun.Status.COMPLETED
    rows = list(run.suggestions.all())
    assert [r.original_text for r in rows] == [WEAK, WORKED]
    assert all(r.decision == OptimizationSuggestion.Decision.PENDING for r in rows)


def test_a_flagged_suggestion_needs_confirmation_before_it_is_accepted(
    run: OptimizationRun, user_a: Any
) -> None:
    item = _by_original(run, WEAK)
    with pytest.raises(Exception) as exc:
        decide(suggestion=item, decision="accepted")
    assert exc.value.get_codes() == "confirmation_required"
    decide(suggestion=item, decision="accepted", confirm_new_facts=True)
    item.refresh_from_db()
    assert item.decision == "accepted"
    assert item.decided_at is not None


def test_an_edit_that_invents_a_number_is_rejected_even_when_confirmed(
    run: OptimizationRun,
) -> None:
    item = _by_original(run, WORKED)
    with pytest.raises(Exception) as exc:
        decide(
            suggestion=item,
            decision="edited",
            final_text="Contributed to the billing service, a 40% speedup",
            confirm_new_facts=True,
        )
    assert exc.value.get_codes() == "critic_rejected"


def test_an_edit_that_adds_a_name_needs_confirmation(run: OptimizationRun) -> None:
    item = _by_original(run, WORKED)
    text = "Contributed to the billing service for Acme Corporation"
    with pytest.raises(Exception) as exc:
        decide(suggestion=item, decision="edited", final_text=text)
    assert exc.value.get_codes() == "confirmation_required"
    decide(suggestion=item, decision="edited", final_text=text, confirm_new_facts=True)
    item.refresh_from_db()
    assert item.final_text == text


def test_apply_creates_a_new_version_and_leaves_the_original_unchanged(
    run: OptimizationRun, version: ResumeVersion, user_a: Any, client_a: APIClient
) -> None:
    decide(suggestion=_by_original(run, WORKED), decision="accepted")
    response = client_a.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json")
    assert response.status_code == 201, response.content
    data = response.json()["data"]
    assert data["version_number"] == 2
    new = ResumeVersion.objects.get(pk=data["version_id"])
    assert new.source == ResumeVersion.Source.REWRITE_ACCEPTED
    assert "- " + CONTRIBUTED in new.content_text.split("\n")
    assert WEAK in new.content_text  # the rejected-by-default flagged line stays as written
    version.refresh_from_db()
    assert version.content_text == TEXT


def test_a_run_applies_only_once_and_decisions_lock_afterwards(
    run: OptimizationRun, user_a: Any, client_a: APIClient
) -> None:
    decide(suggestion=_by_original(run, WORKED), decision="accepted")
    assert (
        client_a.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json").status_code == 201
    )
    assert (
        client_a.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json").status_code == 409
    )
    item = _by_original(run, WEAK)
    with pytest.raises(Exception) as exc:
        decide(suggestion=item, decision="rejected")
    assert exc.value.get_codes() == "already_applied"


def test_apply_needs_at_least_one_chosen_suggestion(
    run: OptimizationRun, client_a: APIClient
) -> None:
    response = client_a.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "nothing_to_apply"


def test_a_rejected_pair_is_not_offered_again_for_the_same_version(
    version: ResumeVersion, user_a: Any
) -> None:
    first = create_run(owner=user_a, resume_version=version, pipeline=_fake_pipeline)
    decide(suggestion=_by_original(first, WEAK), decision="rejected")
    second = create_run(owner=user_a, resume_version=version, pipeline=_fake_pipeline)
    assert [s.original_text for s in second.suggestions.all()] == [WORKED]


def test_replace_lines_keeps_the_bullet_marker_and_reports_unmatched(run: OptimizationRun) -> None:
    chosen = list(run.suggestions.all())
    chosen[1].decision = "accepted"
    ghost = OptimizationSuggestion(
        run=run, position=9, original_text="Never existed", proposed_text="x", origin="rule"
    )
    ghost.save()
    new_text, applied, unmatched = replace_lines(TEXT, [chosen[1], ghost])
    assert "- Contributed to the billing service" in new_text.split("\n")
    assert applied == [str(chosen[1].pk)]
    assert unmatched == [str(ghost.pk)]


def test_compare_shows_a_preview_before_apply_and_the_real_version_after(
    run: OptimizationRun, user_a: Any, client_a: APIClient
) -> None:
    decide(suggestion=_by_original(run, WORKED), decision="accepted")
    preview = client_a.get(f"{API}/optimizations/{run.pk}/compare/").json()["data"]
    assert preview["preview"] is True
    assert preview["counts"]["modified"] >= 1
    assert "scores" in preview and "disclaimer" in preview
    client_a.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json")
    applied = client_a.get(f"{API}/optimizations/{run.pk}/compare/").json()["data"]
    assert applied["preview"] is False
    assert applied["optimised_version_id"] is not None


def test_plain_text_export_is_the_version_text(version: ResumeVersion, client_a: APIClient) -> None:
    response = client_a.get(f"{API}/resume-versions/{version.pk}/export/?file_format=txt")
    assert response.status_code == 200
    assert response["Content-Type"].startswith("text/plain")
    assert response.content.decode("utf-8") == TEXT
    assert response["Cache-Control"] == "private, no-store"


def test_docx_export_is_a_readable_document_with_bold_headings(
    version: ResumeVersion, client_a: APIClient
) -> None:
    response = client_a.get(f"{API}/resume-versions/{version.pk}/export/?file_format=docx")
    assert response.status_code == 200
    assert response.content[:2] == b"PK"
    document = Document(io.BytesIO(response.content))
    paragraphs = {p.text: p for p in document.paragraphs}
    assert "Experience" in paragraphs and paragraphs["Experience"].runs[0].bold is True
    assert "- " + WORKED in paragraphs


def test_export_rejects_unknown_formats(version: ResumeVersion, client_a: APIClient) -> None:
    assert (
        client_a.get(f"{API}/resume-versions/{version.pk}/export/?file_format=pdf").status_code
        == 400
    )


def test_other_users_cannot_see_decide_apply_or_export(
    run: OptimizationRun, version: ResumeVersion, client_b: APIClient, client_a: APIClient
) -> None:
    item = _by_original(run, WORKED)
    assert client_b.get(f"{API}/optimizations/{run.pk}/").status_code == 404
    assert client_b.get(f"{API}/optimizations/{run.pk}/compare/").status_code == 404
    assert (
        client_b.post(f"{API}/optimizations/{run.pk}/apply/", {}, format="json").status_code == 404
    )
    assert (
        client_b.patch(
            f"{API}/optimizations/suggestions/{item.pk}/", {"decision": "rejected"}, format="json"
        ).status_code
        == 404
    )
    assert client_b.get(f"{API}/resume-versions/{version.pk}/export/").status_code == 404
    assert client_b.get(f"{API}/optimizations/").json()["data"] == []


def test_anonymous_requests_are_rejected(anon_client: APIClient, run: OptimizationRun) -> None:
    assert anon_client.get(f"{API}/optimizations/").status_code in {401, 403}
    assert anon_client.post(
        f"{API}/optimizations/{run.pk}/apply/", {}, format="json"
    ).status_code in {401, 403}


def test_api_creates_a_run_through_the_pipeline_entry_point(
    monkeypatch: pytest.MonkeyPatch, client_a: APIClient, version: ResumeVersion
) -> None:
    monkeypatch.setattr("apps.optimizer.services.run_resume_pipeline", _fake_pipeline)
    response = client_a.post(
        f"{API}/optimizations/", {"resume_version": str(version.pk)}, format="json"
    )
    assert response.status_code == 201, response.content
    data = response.json()["data"]
    assert [s["decision"] for s in data["suggestions"]] == ["pending", "pending"]
    assert data["result_version_id"] is None


def test_api_rejects_another_users_version(client_b: APIClient, version: ResumeVersion) -> None:
    response = client_b.post(
        f"{API}/optimizations/", {"resume_version": str(version.pk)}, format="json"
    )
    assert response.status_code == 400

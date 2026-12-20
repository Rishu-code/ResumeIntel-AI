"""Heatmap classification, version diff and their endpoints."""

from __future__ import annotations

from typing import Any

from rest_framework.test import APIClient

from apps.analysis.heatmap import IssueRef, classify_lines, compare_counts, compare_texts
from apps.analysis.services import run_analysis
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"


def _ref(severity: str, source: str = "", ref: str = "", issue_id: str = "ISS-001") -> IssueRef:
    return IssueRef(issue_id, severity, "msg", source, ref)


def _statuses(text: str, issues: list[IssueRef]) -> dict[int, str]:
    return {line["line"]: str(line["status"]) for line in classify_lines(text, issues)}


def test_critical_and_high_are_red_medium_yellow_low_blue() -> None:
    text = "Alpha line\nBeta line\nGamma line"
    assert _statuses(text, [_ref("critical", "Alpha")])[1] == "high_priority"
    assert _statuses(text, [_ref("high", "Beta")])[2] == "high_priority"
    assert _statuses(text, [_ref("medium", "Alpha")])[1] == "needs_improvement"
    assert _statuses(text, [_ref("low", "Gamma")])[3] == "optimization"


def test_worst_severity_wins_when_several_issues_hit_one_line() -> None:
    statuses = _statuses(
        "Alpha line", [_ref("low", "Alpha", issue_id="a"), _ref("high", "Alpha", issue_id="b")]
    )
    assert statuses[1] == "high_priority"


def test_strong_bullet_is_green_only_without_an_issue() -> None:
    text = "- Built payment APIs serving 2M requests\n- Led a team of 4 engineers"
    assert _statuses(text, [])[1] == "strong"
    assert _statuses(text, [_ref("low", "Built payment APIs")])[1] == "optimization"


def test_unnumbered_or_non_action_bullets_are_not_green() -> None:
    assert _statuses("- Built payment APIs", [])[1] == "neutral"
    assert _statuses("- Responsible for tasks 2 times", [])[1] == "neutral"
    assert _statuses("Built 3 services", [])[1] == "neutral"


def test_evidence_line_reference_matches_nonblank_line_number() -> None:
    text = "Header\n\nSecond line\nThird line"
    issues = [_ref("medium", "", "text:line:3")]
    statuses = _statuses(text, issues)
    assert statuses[3] == "needs_improvement"


def test_passed_issues_do_not_highlight() -> None:
    assert _statuses("Alpha line", [_ref("passed", "Alpha")])[1] == "neutral"


def test_compare_texts_reports_added_removed_modified_and_unchanged() -> None:
    ops = compare_texts("a\nb\nc", "a\nB\nc\nd")
    types = [op["type"] for op in ops]
    assert types == ["unchanged", "modified", "unchanged", "added"]
    assert compare_counts(ops) == {"added": 1, "removed": 0, "modified": 1, "unchanged": 2}


def test_compare_texts_removed_block() -> None:
    ops = compare_texts("a\nb\nc", "a\nc")
    assert compare_counts(ops)["removed"] == 1


def test_compare_identical_texts_has_no_changes() -> None:
    counts = compare_counts(compare_texts("a\nb", "a\nb"))
    assert counts == {"added": 0, "removed": 0, "modified": 0, "unchanged": 2}


def _versions(resume: Resume, owner: Any, texts: list[str]) -> list[ResumeVersion]:
    return [
        ResumeVersion.objects.create(
            resume=resume,
            version_number=index,
            source=ResumeVersion.Source.PASTED_TEXT,
            content_text=text,
            created_by=owner,
        )
        for index, text in enumerate(texts, start=1)
    ]


def test_heatmap_endpoint_highlights_latest_version_from_its_analysis(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    [v1] = _versions(
        resume_a, user_a, ["EXPERIENCE\n- Responsible for tasks\n- Built APIs in 2021"]
    )
    run_analysis(owner=user_a, resume_version=v1, target_job=None)
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/heatmap/").json()["data"]
    assert data["version_id"] == str(v1.pk)
    assert data["analysis_required"] is False
    assert data["coordinates_available"] is False
    statuses = [line["status"] for line in data["lines"]]
    assert "needs_improvement" in statuses or "high_priority" in statuses
    assert data["counts"]["neutral"] + sum(
        data["counts"][k] for k in ("strong", "optimization", "needs_improvement", "high_priority")
    ) == len(data["lines"])


def test_heatmap_without_analysis_asks_for_one(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _versions(resume_a, user_a, ["Plain text"])
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/heatmap/").json()["data"]
    assert data["analysis_required"] is True
    assert data["analysis_id"] is None


def test_heatmap_rejects_bad_and_foreign_version_ids(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    [v1] = _versions(resume_a, user_a, ["Plain"])
    assert (
        client_a.get(f"{API}/resumes/{resume_a.pk}/heatmap/?version=not-a-uuid").status_code == 400
    )
    assert (
        client_a.get(
            f"{API}/resumes/{resume_a.pk}/heatmap/?version=00000000-0000-4000-8000-000000000000"
        ).status_code
        == 404
    )
    assert client_a.get(f"{API}/resumes/{resume_a.pk}/heatmap/?version={v1.pk}").status_code == 200


def test_compare_defaults_to_latest_against_previous(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    v1, v2 = _versions(resume_a, user_a, ["a\nb", "a\nB"])
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/compare/").json()["data"]
    assert data["from_version"] == str(v1.pk)
    assert data["to_version"] == str(v2.pk)
    assert data["counts"]["modified"] == 1
    assert data["counts"]["unchanged"] == 1
    assert data["scores"] == {"from": None, "to": None}


def test_compare_includes_scores_when_analysed(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    v1, v2 = _versions(
        resume_a, user_a, ["- Responsible for tasks", "- Built APIs serving 2M requests"]
    )
    run_analysis(owner=user_a, resume_version=v1, target_job=None)
    run_analysis(owner=user_a, resume_version=v2, target_job=None)
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/compare/").json()["data"]
    assert data["scores"]["from"]["overall"] is not None
    assert data["scores"]["to"]["overall"] is not None


def test_compare_needs_two_versions(client_a: APIClient, resume_a: Resume, user_a: Any) -> None:
    _versions(resume_a, user_a, ["only one"])
    response = client_a.get(f"{API}/resumes/{resume_a.pk}/compare/")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "not_enough_versions"


def test_compare_explicit_versions_and_foreign_version_rejected(
    client_a: APIClient, client_b: APIClient, resume_a: Resume, user_a: Any, user_b: Any
) -> None:
    v1, _v2, v3 = _versions(resume_a, user_a, ["x", "y", "z"])
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/compare/?from={v1.pk}&to={v3.pk}").json()[
        "data"
    ]
    assert data["from_number"] == 1 and data["to_number"] == 3
    assert client_a.get(f"{API}/resumes/{resume_a.pk}/compare/?from=bad").status_code == 400
    assert client_b.get(f"{API}/resumes/{resume_a.pk}/compare/").status_code == 404


def test_heatmap_and_compare_require_authentication(
    anon_client: APIClient, resume_a: Resume
) -> None:
    assert anon_client.get(f"{API}/resumes/{resume_a.pk}/heatmap/").status_code in {401, 403}
    assert anon_client.get(f"{API}/resumes/{resume_a.pk}/compare/").status_code in {401, 403}

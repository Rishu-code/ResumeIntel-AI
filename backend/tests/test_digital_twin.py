"""Digital twin (FR-901): schema export, sourced line numbers, in-sync scores, ownership."""

from __future__ import annotations

from typing import Any

import pytest
from jsonschema import ValidationError
from rest_framework.test import APIClient

from apps.analysis.scoring.document import build_document
from apps.analysis.scoring.engine import score_document
from apps.analysis.twin import TWIN_SCHEMA, build_twin, validate_twin
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"
TEXT = (
    "Jane Example\n"
    "Experience\n"
    "Senior Engineer, Acme 2020-2023\n"
    "- Built payment APIs serving 2 million users in 2022\n"
    "- Responsible for on-call\n"
    "Skills\n"
    "Python, Django, Docker\n"
    "Education\n"
    "Bachelor of Science in Computer Science\n"
    "Certifications\n"
    "AWS certified solutions architect\n"
)


def _data(response: Any) -> Any:
    return response.json()["data"]


def _version(resume: Resume, user: Any, text: str, number: int) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume,
        version_number=number,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text=text,
        created_by=user,
    )


def test_export_validates_against_the_schema() -> None:
    twin = build_twin(TEXT)
    validate_twin(twin)
    assert twin["schema_version"] == "1.0.0"
    assert TWIN_SCHEMA["properties"]["schema_version"]["const"] == "1.0.0"


def test_schema_rejects_an_unknown_field() -> None:
    twin = build_twin(TEXT)
    twin["invented"] = "a made-up field"
    with pytest.raises(ValidationError):
        validate_twin(twin)


def test_items_keep_the_line_they_came_from() -> None:
    twin = build_twin(TEXT)
    lines = [line for line in TEXT.splitlines() if line.strip()]
    bullet = twin["roles"][0]["bullets"][0]
    assert lines[bullet["line"] - 1].endswith("Built payment APIs serving 2 million users in 2022")
    assert twin["roles"][0]["heading"]["text"] == "Senior Engineer, Acme 2020-2023"
    assert {s["name"] for s in twin["skills"]} == {"python", "django", "docker"}
    assert twin["education"][0]["degree_level"] == "bachelor"
    assert twin["certifications"][0]["text"] == "aws certified solutions architect"


def test_nothing_is_invented_for_missing_sections() -> None:
    twin = build_twin("Experience\n- Built APIs for the billing team\n")
    assert twin["skills"] == []
    assert twin["education"] == []
    assert twin["certifications"] == []
    assert twin["projects"] == []
    validate_twin(twin)


def test_bullets_before_any_heading_are_kept_under_no_role() -> None:
    twin = build_twin("Experience\n- Built APIs for the billing team\n")
    assert twin["roles"][0]["heading"] is None
    assert twin["roles"][0]["bullets"][0]["text"] == "Built APIs for the billing team"


def test_twin_score_is_the_engine_score(client_a: APIClient, resume_a: Resume, user_a: Any) -> None:
    version = _version(resume_a, user_a, TEXT, 1)
    data = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/twin/"))
    assert data["score"]["overall"] == score_document(build_document(version.content_text)).overall
    assert "not an actual employer ATS result" in data["disclaimer"]
    validate_twin(data["twin"])


def test_twin_follows_the_latest_version(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a, TEXT, 1)
    _version(resume_a, user_a, "Experience\n- Maintained the reporting service\n", 2)
    data = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/twin/"))
    assert data["twin"]["skills"] == []
    assert data["twin"]["roles"][0]["bullets"][0]["text"] == "Maintained the reporting service"


def test_twin_requires_a_version_and_an_owner(
    client_a: APIClient, client_b: APIClient, anon_client: APIClient, resume_a: Resume, user_a: Any
) -> None:
    url = f"{API}/resumes/{resume_a.pk}/twin/"
    assert client_a.get(url).status_code == 409
    _version(resume_a, user_a, TEXT, 1)
    assert client_b.get(url).status_code == 404
    assert anon_client.get(url).status_code in {401, 403}


def test_evidence_endpoint_names_missing_elements_without_inventing(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    _version(resume_a, user_a, TEXT, 1)
    data = _data(client_a.get(f"{API}/resumes/{resume_a.pk}/evidence/"))
    assert data["summary"]["checked"] == 2
    flagged = [c for c in data["claims"] if c["elements_missing"]]
    assert flagged
    for claim in flagged:
        assert {f["element"] for f in claim["flags"]} == set(claim["elements_missing"])
        for flag in claim["flags"]:
            assert not any(ch.isdigit() for ch in flag["suggestion"])

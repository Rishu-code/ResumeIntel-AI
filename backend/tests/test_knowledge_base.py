"""Knowledge base (FR-802): licence gate, approval, retrieval and citations.

The sources here are TEST FIXTURES written for these tests. They are not career guidance and are
not shipped content. The shipped knowledge base is empty until real, licensed sources are ingested.
"""

from __future__ import annotations

from typing import Any

import pytest
from django.db import IntegrityError, transaction
from rest_framework.test import APIClient

from apps.knowledge.models import KnowledgeSource
from apps.knowledge.services import IngestError, approve_source, ingest_source, retrieve
from apps.resumes.models import Resume, ResumeVersion

API = "/api/v1"
pytestmark = pytest.mark.django_db


def _fixture_source(slug: str = "test-fixture-metrics", licence: str = "CC-BY-4.0 (test)") -> Any:
    return ingest_source(
        slug=slug,
        title="TEST FIXTURE: measuring a result",
        licence=licence,
        publisher="test",
        chunks=[
            "A measurable result names a count, a percentage or a time saved. Only use one you have.",  # noqa: E501
            "Name the period in which the work took place, such as a month or a year.",
        ],
    )


def test_ingest_refuses_a_missing_licence() -> None:
    with pytest.raises(IngestError):
        ingest_source(slug="no-licence", title="x", licence="  ", chunks=["text"])


def test_ingest_refuses_empty_chunks() -> None:
    with pytest.raises(IngestError):
        ingest_source(slug="empty", title="x", licence="MIT", chunks=["   "])


def test_draft_sources_are_not_retrieved_until_approved() -> None:
    source = _fixture_source()
    assert source.status == KnowledgeSource.Status.DRAFT
    assert retrieve("measurable result percentage") == []
    approve_source(source)
    hits = retrieve("measurable result percentage")
    assert hits and hits[0]["source_id"] == "test-fixture-metrics"
    assert hits[0]["licence"] == "CC-BY-4.0 (test)"


def test_approval_requires_a_licence_and_is_recorded() -> None:
    source = _fixture_source(slug="approved-later")
    source.licence = ""
    with pytest.raises(IngestError):
        approve_source(source)
    source.licence = "MIT"
    approve_source(source)
    source.refresh_from_db()
    assert source.approved_at is not None


def test_database_refuses_an_approved_source_without_an_approval_date() -> None:
    with pytest.raises(IntegrityError), transaction.atomic():
        KnowledgeSource.objects.create(
            slug="bad-approval",
            title="x",
            licence="MIT",
            status=KnowledgeSource.Status.APPROVED,
            approved_at=None,
        )


def test_retrieval_ranks_by_overlap_and_respects_the_limit() -> None:
    source = _fixture_source(slug="rank-check")
    approve_source(source)
    hits = retrieve("name the period of the work", limit=1)
    assert len(hits) == 1
    assert "period" in hits[0]["text"]
    assert retrieve("   ") == []


def test_evidence_flags_cite_approved_knowledge_when_present(
    client_a: APIClient, resume_a: Resume, user_a: Any
) -> None:
    approve_source(_fixture_source(slug="cited-source"))
    ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text="Experience\n- Wrote unit tests for the login flow\n",
        created_by=user_a,
    )
    data = client_a.get(f"{API}/resumes/{resume_a.pk}/evidence/").json()["data"]
    flags = data["claims"][0]["flags"]
    cited = [k["source_id"] for flag in flags for k in flag["knowledge"]]
    assert "cited-source" in cited


def test_source_list_shows_only_approved_sources(client_a: APIClient) -> None:
    approve_source(_fixture_source(slug="listed-approved"))
    _fixture_source(slug="listed-draft")
    response = client_a.get(f"{API}/knowledge/sources/")
    assert response.status_code == 200
    slugs = [row["slug"] for row in response.json()["data"]]
    assert "listed-approved" in slugs
    assert "listed-draft" not in slugs
    row = next(r for r in response.json()["data"] if r["slug"] == "listed-approved")
    assert row["licence"] == "CC-BY-4.0 (test)"
    assert "chunks" not in row


def test_search_returns_cited_hits_and_respects_limit(client_a: APIClient) -> None:
    approve_source(_fixture_source(slug="search-cited"))
    response = client_a.get(
        f"{API}/knowledge/search/", {"q": "measurable result percentage", "limit": 1}
    )
    assert response.status_code == 200
    hits = response.json()["data"]
    assert len(hits) == 1
    assert hits[0]["source_id"] == "search-cited"
    assert hits[0]["licence"] == "CC-BY-4.0 (test)"
    assert "measurable" in hits[0]["matched_terms"]


def test_search_refuses_an_empty_or_oversized_query(client_a: APIClient) -> None:
    assert client_a.get(f"{API}/knowledge/search/", {"q": "   "}).status_code == 400
    assert client_a.get(f"{API}/knowledge/search/", {"q": "x" * 301}).status_code == 400
    assert client_a.get(f"{API}/knowledge/search/", {"q": "ok", "limit": 11}).status_code == 400


def test_search_hides_draft_sources(client_a: APIClient) -> None:
    _fixture_source(slug="draft-only-search")
    response = client_a.get(f"{API}/knowledge/search/", {"q": "measurable result"})
    assert response.status_code == 200
    assert response.json()["data"] == []


def test_knowledge_endpoints_need_sign_in(client_a: APIClient) -> None:
    anonymous = APIClient()
    assert anonymous.get(f"{API}/knowledge/sources/").status_code in (401, 403)
    assert anonymous.get(f"{API}/knowledge/search/", {"q": "result"}).status_code in (401, 403)

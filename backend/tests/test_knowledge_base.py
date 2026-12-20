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

"""Pilot role pages (FR-701): content validity, draft-only loading and the audit once published."""

from __future__ import annotations

from io import StringIO
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.utils import timezone
from rest_framework.test import APIClient

from apps.seo.audit import audit
from apps.seo.models import RolePage
from apps.seo.pilot_content import load_pilot_pages, read_content

pytestmark = pytest.mark.django_db
API = "/api/v1"


def test_the_pilot_content_is_valid_and_covers_the_two_pilot_roles() -> None:
    items = read_content()
    assert sorted(i["slug"] for i in items) == ["data-analyst", "software-engineer"]
    for item in items:
        page = RolePage(
            status=RolePage.Status.DRAFT,
            **{
                key: item[key]
                for key in (
                    "slug",
                    "path",
                    "role_name",
                    "title",
                    "h1",
                    "meta_description",
                    "intro",
                    "faq",
                )
            },
        )
        page.full_clean()
        assert 2 <= len(item["faq"]) <= 10
        assert 50 <= len(item["meta_description"]) <= 160


def test_loading_creates_drafts_only_and_is_repeatable() -> None:
    first = load_pilot_pages()
    assert sorted(first.created) == ["data-analyst", "software-engineer"]
    assert set(RolePage.objects.values_list("status", flat=True)) == {RolePage.Status.DRAFT}
    second = load_pilot_pages()
    assert second.created == [] and sorted(second.updated) == ["data-analyst", "software-engineer"]
    assert RolePage.objects.count() == 2


def test_drafts_are_not_served_to_the_public(anon_client: APIClient) -> None:
    load_pilot_pages()
    listed = anon_client.get(f"{API}/seo/role-pages/").json()["data"]
    assert listed == []
    assert anon_client.get(f"{API}/seo/role-pages/software-engineer/").status_code == 404


def test_a_published_page_is_never_overwritten() -> None:
    RolePage.objects.create(
        slug="software-engineer",
        path="/resume-checker/software-engineer",
        role_name="Software engineer",
        title="Staff edited title for the page",
        h1="Staff edited heading",
        meta_description="A staff description that is long enough.",
        faq=[
            {"question": "Q one here?", "answer": "A one."},
            {"question": "Q two?", "answer": "A two."},
        ],
        status=RolePage.Status.PUBLISHED,
        published_at=timezone.now(),
    )
    result = load_pilot_pages()
    assert result.skipped_published == ["software-engineer"]
    page = RolePage.objects.get(slug="software-engineer")
    assert page.title == "Staff edited title for the page"
    assert page.status == RolePage.Status.PUBLISHED


def test_once_published_the_pilot_pages_pass_the_audit_without_errors() -> None:
    load_pilot_pages()
    for page in RolePage.objects.all():
        page.status = RolePage.Status.PUBLISHED
        page.published_at = timezone.now()
        page.save()
    errors = [issue for issue in audit() if issue.level == "error"]
    assert errors == []


def test_the_loader_command_reports_counts() -> None:
    out = StringIO()
    call_command("load_pilot_role_pages", stdout=out)
    assert "created=2" in out.getvalue()


def test_invalid_content_is_refused_and_nothing_is_saved() -> None:
    bad: list[dict[str, Any]] = [
        {
            "slug": "bad",
            "path": "/resume-checker/bad",
            "role_name": "Bad",
            "title": "Bad page title here",
            "h1": "Bad",
            "meta_description": "x" * 60,
            "intro": "",
            "faq": [{"question": "Only one?", "answer": "Yes."}],
        }
    ]
    with pytest.raises(ValidationError):  # full_clean: the FAQ needs two entries
        load_pilot_pages(bad)
    assert RolePage.objects.count() == 0

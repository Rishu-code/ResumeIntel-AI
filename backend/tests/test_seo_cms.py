"""SEO and CMS (Phase 16): role pages (FR-701), publish checks, the audit and the sitemap."""

from __future__ import annotations

from datetime import timedelta
from io import StringIO
from typing import Any

import pytest
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.utils import timezone
from rest_framework.test import APIClient

from apps.blog.models import BlogPost
from apps.seo.audit import audit
from apps.seo.models import RolePage, SEOPage, validate_faq
from apps.seo.structured_data import role_page_jsonld

pytestmark = pytest.mark.django_db
API = "/api/v1"

FAQ = [
    {
        "question": "Is the first check free?",
        "answer": "Yes. No sign-up is needed for the first score.",
    },
    {
        "question": "What does the check look at?",
        "answer": "Sections, keywords and bullet structure.",
    },
]


def _role(**overrides: Any) -> RolePage:
    values: dict[str, Any] = {
        "slug": "software-engineer",
        "path": "/resume-checker/software-engineer",
        "role_name": "Software engineer",
        "title": "Software engineer resume checker",
        "h1": "Software engineer resume checker",
        "meta_description": "Check a software engineer resume for ATS structure and evidence gaps.",
        "intro": "A short introduction.",
        "faq": FAQ,
        "status": RolePage.Status.PUBLISHED,
        "published_at": timezone.now(),
    }
    values.update(overrides)
    return RolePage.objects.create(**values)


def _post(**overrides: Any) -> BlogPost:
    values: dict[str, Any] = {
        "title": "How to write a bullet",
        "slug": "how-to-write-a-bullet",
        "excerpt": "A short guide.",
        "body": "Body text.",
        "status": BlogPost.Status.PUBLISHED,
        "published_at": timezone.now(),
    }
    values.update(overrides)
    return BlogPost.objects.create(**values)


# ---------- role pages ----------


def test_draft_role_pages_are_not_public(anon_client: APIClient) -> None:
    _role(
        slug="draft-role",
        path="/resume-checker/draft-role",
        title="Draft role title here",
        status=RolePage.Status.DRAFT,
        published_at=None,
    )
    listed = anon_client.get(f"{API}/seo/role-pages/").json()["data"]
    assert listed == []
    assert anon_client.get(f"{API}/seo/role-pages/draft-role/").status_code == 404


def test_a_published_role_page_returns_faq_and_structured_data(anon_client: APIClient) -> None:
    _role()
    detail = anon_client.get(f"{API}/seo/role-pages/software-engineer/").json()["data"]
    assert detail["h1"] == "Software engineer resume checker"
    assert len(detail["faq"]) == 2
    types = [block["@type"] for block in detail["structured_data"]]
    assert types == ["FAQPage", "SoftwareApplication"]
    faq_block = detail["structured_data"][0]
    assert [q["name"] for q in faq_block["mainEntity"]] == [i["question"] for i in FAQ]


def test_structured_data_is_built_from_stored_text_only() -> None:
    page = _role()
    blocks = role_page_jsonld(page)
    assert blocks[0]["mainEntity"][0]["acceptedAnswer"]["text"] == FAQ[0]["answer"]
    assert "Software engineer" in blocks[1]["name"]


def test_faq_needs_two_to_ten_complete_entries() -> None:
    with pytest.raises(ValidationError):
        validate_faq([FAQ[0]])
    with pytest.raises(ValidationError):
        validate_faq([FAQ[0], {"question": "Empty answer?", "answer": " "}])
    with pytest.raises(ValidationError):
        validate_faq([FAQ[0], {"question": "x", "answer": "y", "extra": "no"}])
    with pytest.raises(ValidationError):
        validate_faq([FAQ[0], {"question": "q" * 201, "answer": "a"}])
    with pytest.raises(ValidationError):
        validate_faq([FAQ[0]] * 11)
    validate_faq(FAQ)


def test_role_page_titles_are_unique() -> None:
    _role()
    with transaction.atomic(), pytest.raises(IntegrityError):
        _role(slug="other", path="/resume-checker/other")  # same title


def test_a_published_role_page_needs_a_date() -> None:
    with transaction.atomic(), pytest.raises(IntegrityError):
        RolePage.objects.create(
            slug="undated",
            path="/resume-checker/undated",
            role_name="X",
            title="Undated role title here",
            h1="X",
            meta_description="y" * 60,
            status=RolePage.Status.PUBLISHED,
            published_at=None,
            faq=FAQ,
        )


# ---------- blog publish check ----------


def test_a_published_post_needs_an_excerpt_and_a_body() -> None:
    post = BlogPost(
        title="T",
        slug="t",
        excerpt="",
        body="",
        status=BlogPost.Status.PUBLISHED,
        published_at=timezone.now(),
    )
    with pytest.raises(ValidationError) as excinfo:
        post.full_clean()
    assert set(excinfo.value.message_dict) == {"excerpt", "body"}
    draft = BlogPost(title="T", slug="t2", status=BlogPost.Status.DRAFT)
    draft.full_clean()  # drafts may be incomplete


# ---------- audit ----------


def test_the_audit_flags_a_title_shared_with_a_role_page() -> None:
    _role(title="Shared title for the pages")
    SEOPage.objects.create(
        path="/about",
        title="Shared title for the pages",
        meta_description="A description long enough to pass the length rule.",
    )
    codes = {(i.level, i.code) for i in audit()}
    assert ("error", "duplicate_title") in codes


def test_missing_descriptions_are_warnings_and_do_not_fail_the_command() -> None:
    SEOPage.objects.create(path="/pricing", title="Pricing and plans")
    out = StringIO()
    call_command("audit_seo", stdout=out)
    assert "WARNING /pricing missing_meta" in out.getvalue()
    assert "0 error(s)" in out.getvalue()


def test_errors_fail_the_command(monkeypatch: pytest.MonkeyPatch) -> None:
    _role(title="Duplicate title for audit test")
    SEOPage.objects.create(
        path="/a",
        title="Duplicate title for audit test",
        meta_description="A description long enough to pass the length rule.",
    )
    with pytest.raises(CommandError):
        call_command("audit_seo", stdout=StringIO())


def test_a_published_post_without_excerpt_is_a_warning_not_an_error() -> None:
    _post(excerpt="", body="Body")  # bypasses full_clean on purpose, to test the audit rule
    codes = {(i.level, i.code) for i in audit()}
    assert ("warning", "missing_excerpt") in codes


# ---------- sitemap ----------


def test_sitemap_entries_include_indexable_pages_and_skip_drafts(anon_client: APIClient) -> None:
    _role()
    _role(
        slug="draft",
        path="/resume-checker/draft",
        title="Draft role title here",
        status=RolePage.Status.DRAFT,
        published_at=None,
    )
    _post()
    _post(
        title="Unpublished",
        slug="unpublished",
        status=BlogPost.Status.DRAFT,
        published_at=None,
        excerpt="",
        body="",
    )
    SEOPage.objects.create(path="/hidden", title="Hidden page title", noindex=True)
    SEOPage.objects.create(path="/pricing", title="Pricing and plans")
    paths = [e["path"] for e in anon_client.get(f"{API}/seo/sitemap-entries/").json()["data"]]
    assert "/resume-checker/software-engineer" in paths
    assert "/blog/how-to-write-a-bullet" in paths
    assert "/pricing" in paths
    assert "/resume-checker/draft" not in paths
    assert "/blog/unpublished" not in paths
    assert "/hidden" not in paths
    assert paths == sorted(paths)


def test_published_at_in_the_past_is_fine_for_role_pages() -> None:
    page = _role(published_at=timezone.now() - timedelta(days=1))
    assert page.status == RolePage.Status.PUBLISHED

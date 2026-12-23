# ruff: noqa: E501
"""Portfolio website analyzer (Phase 19): page checks, the fetch flow and the API.

The network is faked (tests/fake_web.py). Nothing here makes a real request.
"""

from __future__ import annotations

import socket
from typing import Any

import pytest
from rest_framework.test import APIClient

from apps.portfolio import services
from apps.portfolio.analysis import analyse_page
from apps.portfolio.models import PortfolioAnalysis
from apps.portfolio.services import create_portfolio_analysis
from apps.subscriptions.models import UsageRecord
from tests.fake_web import FakeWeb

pytestmark_db = pytest.mark.django_db
API = "/api/v1"
SITE = "portfolio.example"
HOME = f"https://{SITE}/"

GOOD_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Ada Lovelace - Software Engineer</title>
<meta name="description" content="Portfolio of a backend engineer who builds APIs, data pipelines and tooling for small teams.">
<link rel="canonical" href="https://portfolio.example/">
<meta property="og:title" content="Ada Lovelace">
<meta property="og:description" content="Backend projects and contact details.">
<meta property="og:image" content="https://portfolio.example/card.png">
<style>@media (max-width: 600px) { nav { display: none; } }</style>
</head>
<body>
<a href="#main" class="skip-link">Skip to content</a>
<header><nav>
<a href="/projects">Projects</a>
<a href="/about">About</a>
<a href="/contact">Contact</a>
</nav></header>
<main id="main">
<h1>Ada Lovelace</h1>
<section id="projects">
<h2>Projects</h2>
<article class="project-card">
<h3>Payments API</h3>
<p>A REST API for recording payments with idempotent requests, webhooks and audit logs. I designed the data model and wrote the integration tests that run in continuous integration on every change.</p>
<a href="https://github.com/ada/payments">Source code</a>
</article>
<article class="project-card">
<h3>Ledger sync</h3>
<p>A small service that syncs ledger entries between two systems every hour. Built with Python and PostgreSQL, with retry handling and a dashboard for failed batches.</p>
<a href="https://ledger.example/demo">Live demo</a>
</article>
</section>
<section><h2>Contact</h2><p>Write to me by email or through the form below.</p>
<a href="mailto:ada@example.com">Email</a>
<form><label for="name">Name</label><input id="name" type="text"><input type="hidden" name="t" value="x"><button>Send</button></form>
</section>
</main>
<footer><a href="https://www.linkedin.com/in/ada">LinkedIn</a></footer>
<img src="a.png" alt="Ada portrait">
<script>var x = "this script text should not count as project words at all";</script>
</body></html>
"""

POOR_HTML = """<html><head><title>Home</title></head>
<body><div class="content"><p>Hi there</p><img src="x.png">
<a href="https://other.example/x"></a></div>
<meta name="robots" content="noindex"></body></html>"""


def _run(
    html: str,
    *,
    final_url: str = HOME,
    links: dict[str, int | str] | None = None,
    not_checked: int = 0,
    robots: bool = True,
    sitemap: bool = True,
) -> dict[str, Any]:
    return analyse_page(
        html,
        final_url=final_url,
        charset_in_header=False,
        robots_found=robots,
        sitemap_found=sitemap,
        link_statuses=links if links is not None else {f"https://{SITE}/projects": 200},
        links_not_checked=not_checked,
        external_links=1,
    )


def _check(report: dict[str, Any], check_id: str) -> dict[str, str]:
    return next(item for item in report["checks"] if item["id"] == check_id)


# page checks -------------------------------------------------------------------------------


def test_a_well_built_portfolio_passes_every_static_check() -> None:
    report = _run(GOOD_HTML)
    failing = [c for c in report["checks"] if c["status"] in ("fail", "warn")]
    assert failing == [], failing
    assert report["summary"]["fail"] == 0
    assert report["recommendations"] == []


def test_contact_channels_are_named_but_the_address_is_never_stored() -> None:
    report = _run(GOOD_HTML)
    assert {"email link", "contact form", "profile link"} <= set(report["contact_channels"])
    assert "ada@example.com" not in repr(report)


def test_a_poor_page_fails_the_checks_it_should() -> None:
    report = _run(POOR_HTML, final_url="http://portfolio.example/", robots=False, sitemap=False)
    statuses = {c["id"]: c["status"] for c in report["checks"]}
    assert statuses["headings"] == "fail"
    assert statuses["navigation"] == "fail"
    assert statuses["project_presentation"] == "fail"
    assert statuses["contact"] == "fail"
    assert statuses["image_alt"] == "fail"
    assert statuses["html_lang"] == "fail"
    assert statuses["viewport"] == "fail"
    assert statuses["meta_description"] == "fail"
    assert statuses["indexing"] == "fail"
    assert statuses["https"] == "fail"
    assert statuses["link_text"] == "warn"


def test_recommendations_list_the_most_urgent_first() -> None:
    report = _run(POOR_HTML, final_url="http://portfolio.example/")
    priorities = [item["priority"] for item in report["recommendations"]]
    assert priorities == sorted(priorities, key=lambda p: {"high": 0, "medium": 1, "low": 2}[p])
    assert report["recommendations"][0]["priority"] == "high"
    assert all(item["action"] for item in report["recommendations"])


def test_missing_alt_text_is_counted_and_decorative_alt_counts_as_present() -> None:
    html = (
        '<html lang="en"><head><title>A portfolio title here</title></head><body>'
        '<img src="a.png"><img src="b.png" alt=""><img src="c.png" alt="Chart"></body></html>'
    )
    check = _check(_run(html), "image_alt")
    assert check["status"] == "fail"
    assert "1 of 3" in check["detail"]


def test_a_form_field_with_a_label_passes_and_an_unlabelled_one_warns() -> None:
    labelled = '<main><form><label for="e">Email</label><input id="e" type="email"></form></main>'
    unlabelled = '<main><form><input id="e" type="email"></form></main>'
    wrapped = '<main><form><label>Name <input type="text"></label></form></main>'
    assert _check(_run(labelled), "form_labels")["status"] == "pass"
    assert _check(_run(unlabelled), "form_labels")["status"] == "warn"
    assert _check(_run(wrapped), "form_labels")["status"] == "pass"


def test_a_project_section_with_a_script_does_not_count_the_script_as_words() -> None:
    script = "word " * 80
    html = (
        '<html lang="en"><main><h1>Name here</h1>'
        f'<div class="project"><h2>Thing</h2><script>{script}</script>'
        "<p>Short.</p></div>"
        '<div class="project"><h2>Other</h2><p>Short too.</p></div></main></html>'
    )
    check = _check(_run(html), "project_descriptions")
    assert check["status"] == "warn"
    assert "0 of 2" in check["detail"]


def test_an_image_inside_a_project_does_not_break_the_project_block() -> None:
    html = (
        '<html lang="en"><main><h1>Name here</h1>'
        '<article class="project"><img src="a.png" alt="shot"><h3>One</h3>'
        '<a href="https://github.com/a/one">Code</a></article>'
        '<article class="project"><h3>Two</h3><a href="https://ledger.example/">Demo</a></article>'
        "</main></html>"
    )
    report = _run(html)
    assert report["project_sections"] == 2
    assert _check(report, "project_links")["status"] == "pass"


def test_a_projects_list_with_one_item_is_a_warning() -> None:
    html = (
        '<html lang="en"><main><h1>Name here</h1>'
        '<section class="projects"><h2>Projects</h2><ul><li><h3>Only one</h3>'
        "<p>A short line.</p></li></ul></section></main></html>"
    )
    assert _check(_run(html), "project_presentation")["status"] == "warn"


def test_noindex_is_a_failure_and_says_so() -> None:
    check = _check(_run(POOR_HTML), "indexing")
    assert check["status"] == "fail"
    assert "not to index" in check["detail"]


def test_inline_media_queries_are_detected_and_otherwise_stated_as_unknown() -> None:
    assert _check(_run(GOOD_HTML), "responsive_css")["status"] == "pass"
    unknown = _check(_run("<html><main></main></html>"), "responsive_css")
    assert unknown["status"] == "info"
    assert "not read" in unknown["detail"]


def test_a_skip_link_is_recognised() -> None:
    assert _check(_run(GOOD_HTML), "skip_link")["status"] == "pass"
    assert _check(_run(POOR_HTML), "skip_link")["status"] == "info"


def test_broken_same_site_links_are_listed_and_fail() -> None:
    links = {f"https://{SITE}/projects": 200, f"https://{SITE}/gone": 404}
    report = _run(GOOD_HTML, links=links)
    assert report["broken_links"] == [f"https://{SITE}/gone"]
    assert _check(report, "internal_links")["status"] == "fail"


def test_links_skipped_for_time_are_not_reported_as_missing() -> None:
    report = _run("<html><main></main></html>", links={}, not_checked=3)
    check = _check(report, "internal_links")
    assert check["status"] == "info"
    assert "3 same-site link(s) were found but not checked" in check["detail"]


# fetch flow -------------------------------------------------------------------------------


@pytest.fixture
def web() -> FakeWeb:
    fake = FakeWeb()
    fake.host(SITE)
    fake.route(HOME, GOOD_HTML)
    fake.route(f"https://{SITE}/projects", "<html></html>")
    fake.route(f"https://{SITE}/about", "<html></html>")
    fake.route(f"https://{SITE}/sitemap.xml", "<urlset></urlset>", content_type="text/xml")
    return fake


@pytestmark_db
def test_a_good_site_is_checked_and_its_links_are_followed_once(user_a: Any, web: FakeWeb) -> None:
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.status == PortfolioAnalysis.Status.COMPLETED
    assert analysis.final_url == HOME
    assert analysis.report["broken_links"] == [f"https://{SITE}/contact"]
    assert web.calls.count(HOME) == 1
    assert not any("github.com" in call or "ledger.example" in call for call in web.calls)
    assert any(item["id"] == "sitemap" and item["status"] == "pass" for item in analysis.findings)
    assert analysis.report["limits"]


@pytestmark_db
def test_an_address_on_a_private_host_is_refused_before_any_fetch(
    user_a: Any, web: FakeWeb
) -> None:
    web.host("intranet.example", "10.0.0.9")
    analysis = create_portfolio_analysis(
        owner=user_a,
        url="https://intranet.example/",
        opener=web.opener,
        resolver=web.resolver,
    )
    assert analysis.status == PortfolioAnalysis.Status.FAILED
    assert analysis.failure_reason == "unsafe_address"
    assert web.calls == []


@pytestmark_db
def test_robots_that_disallow_the_page_stop_the_check(user_a: Any, web: FakeWeb) -> None:
    web.route(
        f"https://{SITE}/robots.txt", "User-agent: *\nDisallow: /\n", content_type="text/plain"
    )
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.status == PortfolioAnalysis.Status.FAILED
    assert analysis.failure_reason == "disallowed_by_robots"
    assert HOME not in web.calls


@pytestmark_db
def test_a_restricted_site_is_not_fetched(user_a: Any, web: FakeWeb) -> None:
    web.route(f"https://{SITE}/robots.txt", "", status=403, content_type="text/plain")
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.failure_reason == "robots_restricted"
    assert HOME not in web.calls


@pytestmark_db
def test_a_missing_page_is_reported_not_analysed(user_a: Any, web: FakeWeb) -> None:
    web.route(HOME, "gone", status=404)
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.failure_reason == "page_error"
    assert analysis.findings == []


@pytestmark_db
def test_a_pdf_is_not_read_as_a_web_page(user_a: Any, web: FakeWeb) -> None:
    web.route(HOME, b"%PDF-1.4", content_type="application/pdf")
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.failure_reason == "not_html"


@pytestmark_db
def test_a_redirect_into_the_private_network_is_refused(user_a: Any, web: FakeWeb) -> None:
    web.route(HOME, status=302, headers={"Location": "http://127.0.0.1/admin"})
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.failure_reason == "unsafe_address"
    assert "http://127.0.0.1/admin" not in web.calls


@pytestmark_db
def test_the_time_budget_stops_link_checks_and_says_so(
    user_a: Any, web: FakeWeb, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(services, "TIME_BUDGET_SECONDS", -1.0)
    analysis = create_portfolio_analysis(
        owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver
    )
    assert analysis.status == PortfolioAnalysis.Status.COMPLETED
    assert f"https://{SITE}/projects" not in web.calls
    check = next(i for i in analysis.findings if i["id"] == "internal_links")
    assert "not checked" in check["detail"]


@pytestmark_db
def test_each_analysis_records_usage(user_a: Any, web: FakeWeb) -> None:
    create_portfolio_analysis(owner=user_a, url=HOME, opener=web.opener, resolver=web.resolver)
    total = sum(
        row.count
        for row in UsageRecord.objects.filter(
            owner=user_a, feature=UsageRecord.Feature.PORTFOLIO_ANALYSIS
        )
    )
    assert total == 1


# API --------------------------------------------------------------------------------------


@pytest.fixture
def network(web: FakeWeb, monkeypatch: pytest.MonkeyPatch) -> FakeWeb:
    monkeypatch.setattr(services, "default_opener", web.opener)
    monkeypatch.setattr(socket, "getaddrinfo", web.resolver)
    return web


@pytestmark_db
def test_api_analyses_a_public_site(client_a: APIClient, network: FakeWeb) -> None:
    response = client_a.post(f"{API}/portfolio-analyses/", {"url": HOME}, format="json")
    assert response.status_code == 201, response.content
    data = response.json()["data"]
    assert data["status"] == "completed"
    assert data["report"]["summary"]
    assert data["findings"]
    assert "score" not in data


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1/",
        "http://169.254.169.254/latest/meta-data/",
        "file:///etc/passwd",
        "https://user:pass@portfolio.example/",
        "https://portfolio.example:8443/",
        "https://localhost/",
    ],
)
@pytestmark_db
def test_api_refuses_unsafe_addresses_with_a_400(client_a: APIClient, url: str) -> None:
    response = client_a.post(f"{API}/portfolio-analyses/", {"url": url}, format="json")
    assert response.status_code == 400


@pytestmark_db
def test_api_needs_sign_in() -> None:
    response = APIClient().post(f"{API}/portfolio-analyses/", {"url": HOME}, format="json")
    assert response.status_code in (401, 403)


@pytestmark_db
def test_api_hides_other_users_analyses(
    client_a: APIClient, client_b: APIClient, network: FakeWeb
) -> None:
    created = client_a.post(f"{API}/portfolio-analyses/", {"url": HOME}, format="json")
    analysis_id = created.json()["data"]["id"]
    assert client_b.get(f"{API}/portfolio-analyses/{analysis_id}/").status_code == 404
    listing = client_b.get(f"{API}/portfolio-analyses/").json()["data"]
    assert analysis_id not in [row["id"] for row in listing]


@pytestmark_db
def test_api_lists_only_the_callers_analyses(client_a: APIClient, network: FakeWeb) -> None:
    client_a.post(f"{API}/portfolio-analyses/", {"url": HOME}, format="json")
    listing = client_a.get(f"{API}/portfolio-analyses/").json()["data"]
    assert len(listing) == 1

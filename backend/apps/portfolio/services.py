"""Portfolio page analysis (Phase 19). Runs inside the request under a fixed time budget.

Flow: validate the address, check robots.txt, fetch the page through the SSRF-safe fetcher, check
the same-host links, then run the static page checks. The analyzer keeps no copy of the page.
"""

from __future__ import annotations

import socket
import time
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from django.db import transaction

from apps.portfolio.analysis import analyse_page, internal_links, parse_page
from apps.portfolio.models import PortfolioAnalysis
from apps.subscriptions.models import UsageRecord
from apps.subscriptions.services import record_usage
from core.audit import record
from core.safe_http import (
    DEFAULT_MAX_BYTES,
    Fetched,
    Opener,
    Resolver,
    UnsafeURL,
    check_target,
    default_opener,
    fetch_public,
)
from core.web_policy import RobotsPolicy

TIME_BUDGET_SECONDS = 25.0
LINK_MAX_BYTES = 200_000
SITEMAP_MAX_BYTES = 500_000
HTML_TYPES = ("text/html", "application/xhtml+xml")
LIMITS = (
    "Only public http and https pages on ports 80 and 443 are read. The page's own HTML is "
    "checked. Scripts, stylesheets and images are not fetched, so layout is not rendered. Up to "
    "15 same-host links are checked within a 25-second budget. External links are listed only. "
    "robots.txt is respected for every address checked."
)


def _run_checks(
    analysis: PortfolioAnalysis,
    *,
    opener: Opener,
    resolver: Resolver,
    started: float,
) -> dict[str, Any]:
    def fetch(url: str, max_bytes: int = DEFAULT_MAX_BYTES) -> Fetched:
        return fetch_public(url, opener=opener, resolver=resolver, max_bytes=max_bytes)

    # Address checks come first, so an unsafe host is reported as such and not as missing robots.
    check_target(analysis.url, resolver)
    policy = RobotsPolicy(lambda robots_url: fetch(robots_url, 100_000))
    decision = policy.check(analysis.url)
    if not decision.allowed:
        return {"refused": decision.reason}

    page = fetch(analysis.url)
    if page.status >= 400:
        return {"refused": "page_error", "status": page.status}
    if not page.content_type.lower().startswith(HTML_TYPES):
        return {"refused": "not_html"}

    robots_found = policy.check(analysis.url).reason == "rules_read"
    parts = urlsplit(page.url)
    sitemap_url = urlunsplit((parts.scheme, parts.netloc, "/sitemap.xml", "", ""))
    sitemap_found = False
    if policy.check(sitemap_url).allowed:
        try:
            sitemap_found = 200 <= fetch(sitemap_url, SITEMAP_MAX_BYTES).status < 300
        except UnsafeURL:
            sitemap_found = False

    html = page.text
    links, external = internal_links(parse_page(html), page.url)
    statuses: dict[str, int | str] = {}
    not_checked = 0
    for index, link in enumerate(links):
        if time.monotonic() - started > TIME_BUDGET_SECONDS:
            not_checked = len(links) - index
            break
        if not policy.check(link).allowed:
            not_checked += 1
            continue
        try:
            statuses[link] = fetch_public(
                link, opener=opener, resolver=resolver, max_bytes=LINK_MAX_BYTES
            ).status
        except UnsafeURL as exc:
            statuses[link] = exc.reason
    report = analyse_page(
        html,
        final_url=page.url,
        charset_in_header="charset=" in page.content_type.lower(),
        robots_found=robots_found,
        sitemap_found=sitemap_found,
        link_statuses=statuses,
        links_not_checked=not_checked,
        external_links=external,
    )
    report["final_url"] = page.url
    report["redirects"] = page.redirects
    report["robots"] = decision.reason
    return report


@transaction.atomic
def create_portfolio_analysis(
    *,
    owner: Any,
    url: str,
    opener: Opener | None = None,
    resolver: Resolver | None = None,
) -> PortfolioAnalysis:
    """Creates the record, runs the checks and stores the result. Refused pages are FAILED."""
    analysis = PortfolioAnalysis.objects.create(owner=owner, url=url)
    record_usage(owner, UsageRecord.Feature.PORTFOLIO_ANALYSIS)
    started = time.monotonic()
    try:
        outcome = _run_checks(
            analysis,
            opener=opener or default_opener,
            resolver=resolver or socket.getaddrinfo,
            started=started,
        )
    except UnsafeURL as exc:
        outcome = {"refused": exc.reason, "message": exc.message}

    if "refused" in outcome:
        analysis.status = PortfolioAnalysis.Status.FAILED
        analysis.failure_reason = outcome["refused"]
        analysis.report = {"limits": LIMITS, **outcome}
    else:
        analysis.status = PortfolioAnalysis.Status.COMPLETED
        analysis.final_url = outcome["final_url"]
        analysis.findings = outcome["checks"]
        analysis.report = {
            "limits": LIMITS,
            "summary": outcome["summary"],
            "recommendations": outcome["recommendations"],
            "contact_channels": outcome["contact_channels"],
            "broken_links": outcome["broken_links"],
            "project_sections": outcome["project_sections"],
            "redirects": outcome["redirects"],
            "robots": outcome["robots"],
        }
    analysis.save()
    record(
        "portfolio_analysis.completed",
        actor=owner,
        obj=analysis,
        metadata={"status": analysis.status, "reason": analysis.failure_reason},
    )
    return analysis

"""SSRF protection and robots.txt policy for the public page analyzers (Phase 19).

No test makes a real network request. DNS and responses come from FakeWeb.
"""

from __future__ import annotations

import pytest

from core.safe_http import (
    MAX_URL_LENGTH,
    UnsafeURL,
    check_syntax,
    fetch_public,
    is_public_address,
)
from core.web_policy import RobotsPolicy
from tests.fake_web import FakeWeb


@pytest.mark.parametrize(
    "url",
    [
        "ftp://example.com/",
        "file:///etc/passwd",
        "javascript:alert(1)",
        "gopher://example.com/",
        "https://user:secret@example.com/",
        "https://example.com:8080/",
        "https://localhost/",
        "https://printer.local/",
        "https://metadata.internal/",
        "https://intranet/",
        "http://127.0.0.1/",
        "http://10.0.0.5/admin",
        "http://169.254.169.254/latest/meta-data/",
        "http://[::1]/",
        "http://[::ffff:127.0.0.1]/",
        "http://[fc00::1]/",
        "https://exa mple.com/",
        "https://example.com/\n",
        "",
    ],
)
def test_unsafe_or_malformed_addresses_are_refused(url: str) -> None:
    with pytest.raises(UnsafeURL):
        check_syntax(url)


def test_a_very_long_address_is_refused() -> None:
    with pytest.raises(UnsafeURL):
        check_syntax("https://example.com/" + "a" * MAX_URL_LENGTH)


def test_a_public_https_address_passes_the_syntax_check() -> None:
    assert check_syntax("https://Example.com/projects?x=1") == (
        "https",
        "example.com",
        443,
        "/projects?x=1",
    )


@pytest.mark.parametrize(
    ("address", "public"),
    [
        ("8.8.8.8", True),
        ("2606:4700:4700::1111", True),
        ("127.0.0.1", False),
        ("10.1.2.3", False),
        ("192.168.1.1", False),
        ("172.16.0.1", False),
        ("100.64.0.1", False),
        ("169.254.169.254", False),
        ("0.0.0.0", False),  # noqa: S104
        ("224.0.0.1", False),
        ("::1", False),
        ("fe80::1", False),
        ("fc00::1", False),
        ("::ffff:10.0.0.1", False),
        ("not-an-ip", False),
    ],
)
def test_public_address_rule(address: str, public: bool) -> None:
    assert is_public_address(address) is public


def test_a_host_name_that_resolves_to_a_private_address_is_refused() -> None:
    web = FakeWeb(dns={"rebind.example": "10.0.0.7"})
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://rebind.example/", opener=web.opener, resolver=web.resolver)
    assert caught.value.reason == "unsafe_address"
    assert web.calls == []


def test_one_private_answer_among_public_answers_is_enough_to_refuse() -> None:
    def mixed(host: str, port: int, *args: object, **kwargs: object) -> list[tuple[object, ...]]:
        import socket

        return [
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", port)),
            (socket.AF_INET, socket.SOCK_STREAM, 6, "", ("127.0.0.1", port)),
        ]

    web = FakeWeb()
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://mixed.example/", opener=web.opener, resolver=mixed)
    assert caught.value.reason == "unsafe_address"
    assert web.calls == []


def test_an_unknown_host_is_a_fetch_failure_not_a_crash() -> None:
    web = FakeWeb()
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://nowhere.example/", opener=web.opener, resolver=web.resolver)
    assert caught.value.reason == "fetch_failed"


def test_a_redirect_to_a_private_address_is_refused_before_it_is_requested() -> None:
    web = FakeWeb(dns={"site.example": "8.8.8.8"})
    web.route(
        "https://site.example/",
        status=302,
        headers={"Location": "http://127.0.0.1/admin"},
    )
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://site.example/", opener=web.opener, resolver=web.resolver)
    assert caught.value.reason == "unsafe_address"
    assert web.calls == ["https://site.example/"], "the private hop must never be requested"


def test_a_redirect_to_a_public_address_is_followed_and_recorded() -> None:
    web = FakeWeb(dns={"old.example": "8.8.8.8", "new.example": "8.8.4.4"})
    web.route("https://old.example/", status=301, headers={"Location": "https://new.example/home"})
    web.route("https://new.example/home", "<html></html>")
    fetched = fetch_public("https://old.example/", opener=web.opener, resolver=web.resolver)
    assert fetched.url == "https://new.example/home"
    assert fetched.redirects == ["https://old.example/"]
    assert fetched.status == 200


def test_a_relative_redirect_stays_on_the_same_host() -> None:
    web = FakeWeb(dns={"site.example": "8.8.8.8"})
    web.route("https://site.example/a", status=302, headers={"Location": "/b"})
    web.route("https://site.example/b", "<html></html>")
    fetched = fetch_public("https://site.example/a", opener=web.opener, resolver=web.resolver)
    assert fetched.url == "https://site.example/b"


def test_a_redirect_loop_stops_at_the_limit() -> None:
    web = FakeWeb(dns={"loop.example": "8.8.8.8"})
    web.route("https://loop.example/", status=302, headers={"Location": "https://loop.example/"})
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://loop.example/", opener=web.opener, resolver=web.resolver)
    assert caught.value.reason == "too_many_redirects"


def test_a_redirect_without_a_location_is_a_fetch_failure() -> None:
    web = FakeWeb(dns={"odd.example": "8.8.8.8"})
    web.route("https://odd.example/", status=302)
    with pytest.raises(UnsafeURL) as caught:
        fetch_public("https://odd.example/", opener=web.opener, resolver=web.resolver)
    assert caught.value.reason == "fetch_failed"


def test_a_page_larger_than_the_limit_is_refused() -> None:
    web = FakeWeb(dns={"big.example": "8.8.8.8"})
    web.route("https://big.example/", "x" * 5000)
    with pytest.raises(UnsafeURL) as caught:
        fetch_public(
            "https://big.example/",
            opener=web.opener,
            resolver=web.resolver,
            max_bytes=1000,
        )
    assert caught.value.reason == "too_large"


def test_the_checked_addresses_are_the_ones_the_connection_uses() -> None:
    seen: list[tuple[str, ...]] = []

    def opener(target, timeout, max_bytes):  # type: ignore[no-untyped-def]
        seen.append(target.addresses)
        return 200, {"content-type": "text/html"}, b"<html></html>"

    web = FakeWeb(dns={"pin.example": "8.8.8.8"})
    fetch_public("https://pin.example/", opener=opener, resolver=web.resolver)
    assert seen == [("8.8.8.8",)], "the connection must use the address that was checked"


def test_charset_is_read_from_the_content_type() -> None:
    web = FakeWeb(dns={"enc.example": "8.8.8.8"})
    web.route(
        "https://enc.example/",
        "<p>caf\xe9</p>".encode("latin-1"),
        content_type="text/html; charset=iso-8859-1",
    )
    fetched = fetch_public("https://enc.example/", opener=web.opener, resolver=web.resolver)
    assert fetched.charset == "iso-8859-1"
    assert "café" in fetched.text


# robots.txt --------------------------------------------------------------------------------


def _policy(web: FakeWeb, robots: str | None = None, status: int = 200) -> RobotsPolicy:
    web.dns.setdefault("site.example", "8.8.8.8")
    if robots is not None:
        web.route(
            "https://site.example/robots.txt", robots, status=status, content_type="text/plain"
        )
    else:
        web.route("https://site.example/robots.txt", "", status=status, content_type="text/plain")

    def fetch(url: str):  # type: ignore[no-untyped-def]
        return fetch_public(url, opener=web.opener, resolver=web.resolver)

    return RobotsPolicy(fetch)


def test_robots_rules_are_applied_to_our_agent() -> None:
    web = FakeWeb()
    policy = _policy(web, "User-agent: *\nDisallow: /private/\n")
    assert policy.check("https://site.example/about").allowed
    blocked = policy.check("https://site.example/private/notes")
    assert not blocked.allowed
    assert blocked.reason == "disallowed_by_robots"


def test_a_rule_for_our_agent_name_blocks_us() -> None:
    web = FakeWeb()
    policy = _policy(web, "User-agent: ResumeIntelAnalyzer\nDisallow: /\n")
    assert not policy.check("https://site.example/").allowed


def test_a_missing_robots_file_means_no_rules() -> None:
    web = FakeWeb()
    policy = _policy(web, status=404)
    decision = policy.check("https://site.example/anything")
    assert decision.allowed and decision.reason == "no_rules"


@pytest.mark.parametrize("status", [401, 403])
def test_a_restricted_robots_file_blocks_everything(status: int) -> None:
    web = FakeWeb()
    policy = _policy(web, status=status)
    decision = policy.check("https://site.example/")
    assert not decision.allowed and decision.reason == "robots_restricted"


def test_a_server_error_on_robots_fails_closed() -> None:
    web = FakeWeb()
    policy = _policy(web, status=503)
    decision = policy.check("https://site.example/")
    assert not decision.allowed and decision.reason == "robots_unavailable"


def test_an_unreachable_robots_file_fails_closed() -> None:
    web = FakeWeb()
    policy = RobotsPolicy(lambda url: fetch_public(url, opener=web.opener, resolver=web.resolver))
    decision = policy.check("https://absent.example/")
    assert not decision.allowed


def test_robots_is_read_once_per_origin() -> None:
    web = FakeWeb()
    policy = _policy(web, "User-agent: *\nDisallow: /x\n")
    policy.check("https://site.example/a")
    policy.check("https://site.example/b")
    policy.check("https://site.example/x")
    robots_requests = [call for call in web.calls if call.endswith("/robots.txt")]
    assert len(robots_requests) == 1

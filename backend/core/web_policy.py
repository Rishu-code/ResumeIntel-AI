"""robots.txt policy for the public page analyzers. Checks what a site allows before fetching.

Decisions follow the usual robots.txt conventions:
- 2xx: the rules are read and applied to our user agent.
- 404 or 410 and other 4xx (except 401 and 403): no rules, so everything is allowed.
- 401 or 403: access is restricted, so nothing is fetched.
- 5xx, a refused address or a network error: the rules cannot be confirmed, so nothing is fetched.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from urllib import robotparser
from urllib.parse import urlsplit, urlunsplit

from core.safe_http import Fetched, UnsafeURL

ROBOTS_AGENT_NAME = "ResumeIntelAnalyzer"

Fetch = Callable[[str], Fetched]


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str


class RobotsPolicy:
    """Caches one robots.txt read per origin for the length of one analysis."""

    def __init__(self, fetch: Fetch) -> None:
        self._fetch = fetch
        self._cache: dict[tuple[str, str], tuple[robotparser.RobotFileParser | None, Decision]] = {}

    def _robots_url(self, url: str) -> tuple[str, tuple[str, str]]:
        parts = urlsplit(url)
        origin = (parts.scheme.lower(), parts.netloc.lower())
        return urlunsplit((parts.scheme, parts.netloc, "/robots.txt", "", "")), origin

    def _load(self, url: str) -> tuple[robotparser.RobotFileParser | None, Decision]:
        robots_url, origin = self._robots_url(url)
        if origin in self._cache:
            return self._cache[origin]
        try:
            fetched = self._fetch(robots_url)
        except UnsafeURL:
            result: tuple[robotparser.RobotFileParser | None, Decision] = (
                None,
                Decision(False, "robots_unavailable"),
            )
        else:
            result = self._interpret(fetched)
        self._cache[origin] = result
        return result

    @staticmethod
    def _interpret(fetched: Fetched) -> tuple[robotparser.RobotFileParser | None, Decision]:
        status = fetched.status
        if 200 <= status < 300:
            parser = robotparser.RobotFileParser()
            parser.parse(fetched.text.splitlines())
            return parser, Decision(True, "rules_read")
        if status in (401, 403):
            return None, Decision(False, "robots_restricted")
        if status in (404, 410) or 400 <= status < 500:
            return None, Decision(True, "no_rules")
        return None, Decision(False, "robots_unavailable")

    def check(self, url: str) -> Decision:
        """Returns whether our analyzer may fetch this URL."""
        parser, decision = self._load(url)
        if not decision.allowed or parser is None:
            return decision
        if parser.can_fetch(ROBOTS_AGENT_NAME, url):
            return Decision(True, "allowed")
        return Decision(False, "disallowed_by_robots")

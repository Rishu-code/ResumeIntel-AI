"""Read-only GitHub REST client for the public profile analyzer (Phase 19).

- Only public data is requested. The optional server token (settings.GITHUB_API_TOKEN) is used to
  raise the rate limit. It grants read access to public data only. Nothing here asks for private
  repositories, and no user's own token is ever used.
- Rate limits are read from the response headers. The analysis stops early when the remaining
  budget gets low, and it reports that it did so.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote

API_BASE = "https://api.github.com"
USER_AGENT = "ResumeIntel-GitHubAnalyzer/1.0"
TIMEOUT_SECONDS = 10.0
API_VERSION = "2022-11-28"


class GitHubError(Exception):
    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


@dataclass(frozen=True)
class GitHubResponse:
    status: int
    data: Any
    remaining: int | None


# (path, headers) -> (status, headers, body bytes). Injectable so tests never reach the network.
Transport = Callable[[str, dict[str, str]], tuple[int, dict[str, str], bytes]]


def _urllib_transport(url: str, headers: dict[str, str]) -> tuple[int, dict[str, str], bytes]:
    request = urllib.request.Request(url, headers=headers, method="GET")  # noqa: S310
    try:
        # The URL is always https://api.github.com plus a path built in this module.
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            return (
                response.status,
                {k.lower(): v for k, v in response.headers.items()},
                response.read(),
            )
    except urllib.error.HTTPError as exc:
        return exc.code, {k.lower(): v for k, v in exc.headers.items()}, exc.read()
    except OSError as exc:
        raise GitHubError("unavailable", "GitHub could not be reached.") from exc


class GitHubClient:
    def __init__(self, token: str = "", *, transport: Transport | None = None) -> None:
        self._token = token
        self._transport = transport or _urllib_transport
        self.calls = 0
        self.remaining: int | None = None

    def _headers(self) -> dict[str, str]:
        headers = {
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": API_VERSION,
            "User-Agent": USER_AGENT,
        }
        if self._token:
            headers["Authorization"] = f"Bearer {self._token}"
        return headers

    def get(self, path: str) -> GitHubResponse:
        """GET a path under the API root. Errors other than 404 raise GitHubError."""
        self.calls += 1
        status, headers, body = self._transport(f"{API_BASE}{path}", self._headers())
        remaining = headers.get("x-ratelimit-remaining")
        if remaining is not None and remaining.isdigit():
            self.remaining = int(remaining)
        if status == 404:
            return GitHubResponse(status, None, self.remaining)
        if status in (403, 429) and self.remaining == 0:
            raise GitHubError("rate_limited", "The GitHub rate limit was reached. Try again later.")
        if status >= 400:
            raise GitHubError("unavailable", "GitHub returned an error. Try again later.")
        try:
            data = json.loads(body.decode("utf-8")) if body else None
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise GitHubError("unavailable", "GitHub returned an unreadable response.") from exc
        return GitHubResponse(status, data, self.remaining)


def repo_path(owner: str, name: str) -> str:
    return f"/repos/{quote(owner, safe='')}/{quote(name, safe='')}"


def user_path(username: str) -> str:
    return f"/users/{quote(username, safe='')}"

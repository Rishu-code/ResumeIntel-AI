"""A fake network for the public-page analyzers. No test makes a real request.

`dns` maps host names to the addresses they resolve to. `routes` maps full URLs to responses.
Every opener call is recorded in `calls`, so tests can check what was (and was not) requested.
"""

from __future__ import annotations

import socket
from typing import Any


class FakeWeb:
    def __init__(self, dns: dict[str, str] | None = None) -> None:
        self.dns: dict[str, str] = dns if dns is not None else {}
        self.routes: dict[str, tuple[int, dict[str, str], bytes]] = {}
        self.calls: list[str] = []

    def host(self, name: str, address: str = "8.8.8.8") -> None:
        self.dns[name] = address

    def route(
        self,
        url: str,
        body: str | bytes = b"",
        *,
        status: int = 200,
        content_type: str = "text/html; charset=utf-8",
        headers: dict[str, str] | None = None,
    ) -> None:
        raw = body.encode() if isinstance(body, str) else body
        merged = {"content-type": content_type} if content_type else {}
        merged.update({key.lower(): value for key, value in (headers or {}).items()})
        self.routes[url] = (status, merged, raw)

    def resolver(self, host: str, port: int, *args: Any, **kwargs: Any) -> list[tuple[Any, ...]]:
        if host not in self.dns:
            raise socket.gaierror(f"no such host: {host}")
        address = self.dns[host]
        family = socket.AF_INET6 if ":" in address else socket.AF_INET
        return [(family, socket.SOCK_STREAM, 6, "", (address, port))]

    def opener(
        self, target: Any, timeout: float, max_bytes: int
    ) -> tuple[int, dict[str, str], bytes]:
        self.calls.append(target.url)
        if target.url not in self.routes:
            return 404, {"content-type": "text/plain"}, b"not found"
        status, headers, body = self.routes[target.url]
        return status, dict(headers), body[: max_bytes + 1]

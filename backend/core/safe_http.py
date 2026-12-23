"""Outbound fetches of user-supplied URLs with SSRF protection.

Rules, applied to the first request and to every redirect:
- Only http and https. No credentials in the URL. Only ports 80 and 443.
- The host must contain a dot, must not be a local or internal name, and must not be a literal
  IP address unless that address is public.
- Every address the host resolves to must be globally routable. Loopback, private, link-local,
  shared, multicast, reserved and unspecified addresses are refused, including IPv4-mapped IPv6.
- The connection is made to a checked address directly, so DNS cannot change its answer between
  the check and the connection. TLS still verifies the certificate against the host name.
- Redirects are followed by hand, each hop is checked again, and there is a fixed maximum.
- Response size and time are capped.
"""

from __future__ import annotations

import http.client
import ipaddress
import re
import socket
import ssl
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import urljoin, urlsplit

USER_AGENT = "ResumeIntel-Analyzer/1.0 (+public page check)"
ALLOWED_SCHEMES = frozenset({"http", "https"})
ALLOWED_PORTS = frozenset({80, 443})
BLOCKED_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal", ".lan", ".home.arpa")
MAX_URL_LENGTH = 500
MAX_REDIRECTS = 3
DEFAULT_TIMEOUT = 5.0
DEFAULT_MAX_BYTES = 1_000_000
REDIRECT_CODES = frozenset({301, 302, 303, 307, 308})
_CONTROL_OR_SPACE = re.compile(r"[\x00-\x20\x7f]")

Resolver = Callable[..., Any]


class UnsafeURL(Exception):
    """A URL was refused or could not be fetched. `reason` is a short stable code."""

    def __init__(self, reason: str, message: str) -> None:
        super().__init__(message)
        self.reason = reason
        self.message = message


@dataclass(frozen=True)
class Target:
    url: str
    scheme: str
    host: str
    port: int
    path: str
    addresses: tuple[str, ...]

    @property
    def host_header(self) -> str:
        default = 443 if self.scheme == "https" else 80
        return self.host if self.port == default else f"{self.host}:{self.port}"


@dataclass
class Fetched:
    url: str
    status: int
    content_type: str
    charset: str | None
    body: bytes
    redirects: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return self.body.decode(self.charset or "utf-8", errors="replace")


Opener = Callable[[Target, float, int], tuple[int, dict[str, str], bytes]]


def is_public_address(raw: str) -> bool:
    try:
        ip: ipaddress.IPv4Address | ipaddress.IPv6Address = ipaddress.ip_address(raw)
    except ValueError:
        return False
    if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
        ip = ip.ipv4_mapped
    return bool(ip.is_global) and not ip.is_multicast


def check_syntax(raw: str) -> tuple[str, str, int, str]:
    """Checks the text of a URL before any network access. Returns (scheme, host, port, path)."""
    if not isinstance(raw, str) or not raw or len(raw) > MAX_URL_LENGTH:
        raise UnsafeURL("invalid_url", "Enter a full web address of 500 characters or fewer.")
    if _CONTROL_OR_SPACE.search(raw):
        raise UnsafeURL("invalid_url", "The address contains spaces or control characters.")
    try:
        parts = urlsplit(raw)
        port = parts.port
    except ValueError as exc:
        raise UnsafeURL("invalid_url", "The address is not valid.") from exc
    scheme = parts.scheme.lower()
    if scheme not in ALLOWED_SCHEMES:
        raise UnsafeURL("invalid_url", "Only http and https addresses can be checked.")
    if parts.username is not None or parts.password is not None:
        raise UnsafeURL("invalid_url", "Addresses with a user name or password are not accepted.")
    host = (parts.hostname or "").lower().rstrip(".")
    if not host:
        raise UnsafeURL("invalid_url", "The address has no host name.")
    resolved_port = port or (443 if scheme == "https" else 80)
    if resolved_port not in ALLOWED_PORTS:
        raise UnsafeURL("invalid_url", "Only the standard web ports (80 and 443) are checked.")
    try:
        ipaddress.ip_address(host)
    except ValueError:
        if "." not in host or host.endswith(BLOCKED_SUFFIXES) or host == "localhost":
            raise UnsafeURL(
                "unsafe_address", "That host name is not a public web address."
            ) from None
    else:
        if not is_public_address(host):
            raise UnsafeURL("unsafe_address", "That address is not a public web address.")
    path = parts.path or "/"
    if parts.query:
        path = f"{path}?{parts.query}"
    return scheme, host, resolved_port, path


def resolve_public(
    host: str, port: int, resolver: Resolver = socket.getaddrinfo
) -> tuple[str, ...]:
    """Returns the host's addresses, or raises if any of them is not public."""
    try:
        infos = resolver(host, port, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise UnsafeURL("fetch_failed", "The host name could not be found.") from exc
    except OSError as exc:
        raise UnsafeURL("fetch_failed", "The host name could not be checked.") from exc
    addresses: list[str] = []
    for info in infos:
        address = str(info[4][0])
        if not is_public_address(address):
            raise UnsafeURL("unsafe_address", "The host points at a private or local address.")
        if address not in addresses:
            addresses.append(address)
    if not addresses:
        raise UnsafeURL("fetch_failed", "The host name has no address.")
    return tuple(addresses)


def check_target(url: str, resolver: Resolver = socket.getaddrinfo) -> Target:
    scheme, host, port, path = check_syntax(url)
    addresses = resolve_public(host, port, resolver)
    return Target(url=url, scheme=scheme, host=host, port=port, path=path, addresses=addresses)


def default_opener(
    target: Target, timeout: float, max_bytes: int
) -> tuple[int, dict[str, str], bytes]:
    """Connects to a checked address and sends one GET. Never follows redirects itself."""
    sock: socket.socket | None = None
    last_error: OSError | None = None
    for address in target.addresses:
        try:
            sock = socket.create_connection((address, target.port), timeout=timeout)
            break
        except OSError as exc:
            last_error = exc
    if sock is None:
        raise UnsafeURL("fetch_failed", "The site could not be reached.") from last_error
    conn = http.client.HTTPConnection(target.host, target.port, timeout=timeout)
    try:
        if target.scheme == "https":
            sock = ssl.create_default_context().wrap_socket(sock, server_hostname=target.host)
        conn.sock = sock
        conn.request(
            "GET",
            target.path,
            headers={
                "Host": target.host_header,
                "User-Agent": USER_AGENT,
                "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.1",
                "Accept-Encoding": "identity",
                "Connection": "close",
            },
        )
        response = conn.getresponse()
        body = bytearray()
        while len(body) <= max_bytes:
            chunk = response.read(16_384)
            if not chunk:
                break
            body.extend(chunk)
        headers = {key.lower(): value for key, value in response.getheaders()}
        return response.status, headers, bytes(body[: max_bytes + 1])
    except (OSError, ssl.SSLError, http.client.HTTPException) as exc:
        raise UnsafeURL("fetch_failed", "The site could not be fetched.") from exc
    finally:
        conn.close()
        if sock is not None:
            sock.close()


def _charset(content_type: str) -> str | None:
    match = re.search(r"charset=([\w.-]+)", content_type, re.IGNORECASE)
    return match.group(1) if match else None


def fetch_public(
    url: str,
    *,
    opener: Opener = default_opener,
    resolver: Resolver = socket.getaddrinfo,
    timeout: float = DEFAULT_TIMEOUT,
    max_bytes: int = DEFAULT_MAX_BYTES,
) -> Fetched:
    """Fetches a public page. Every hop is checked. Raises UnsafeURL when a hop is refused."""
    current = url
    hops: list[str] = []
    for _ in range(MAX_REDIRECTS + 1):
        target = check_target(current, resolver)
        status, headers, body = opener(target, timeout, max_bytes)
        if status in REDIRECT_CODES:
            location = headers.get("location", "")
            if not location:
                raise UnsafeURL("fetch_failed", "The site redirected without a new address.")
            hops.append(target.url)
            current = urljoin(target.url, location)
            continue
        if len(body) > max_bytes:
            raise UnsafeURL("too_large", "The page is larger than the analyzer will read.")
        content_type = headers.get("content-type", "")
        return Fetched(
            url=target.url,
            status=status,
            content_type=content_type,
            charset=_charset(content_type),
            body=body,
            redirects=hops,
        )
    raise UnsafeURL("too_many_redirects", "The site redirected too many times.")

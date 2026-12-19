"""Session authentication with an absolute lifetime.

Sessions are the access credential (an HttpOnly cookie). The idle timeout slides on each
request (SESSION_COOKIE_AGE). The absolute limit (SESSION_ABSOLUTE_MAX_AGE) is measured from
login and is not extended by refresh, so a stolen session cannot be kept alive forever.
"""

from __future__ import annotations

from typing import Any

from django.conf import settings
from django.contrib.auth import logout
from django.http import HttpRequest
from django.utils import timezone
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework import exceptions
from rest_framework.authentication import SessionAuthentication as DRFSessionAuthentication

ISSUED_AT_KEY = "auth_issued_at"


def mark_session_issued(request: HttpRequest) -> None:
    """Record when this session was created by a login. Called once per login."""
    request.session[ISSUED_AT_KEY] = timezone.now().timestamp()


def session_issued_at(request: HttpRequest) -> float | None:
    value = request.session.get(ISSUED_AT_KEY)
    return float(value) if value is not None else None


class SessionAuthentication(DRFSessionAuthentication):
    """DRF session auth (CSRF enforced for unsafe methods) plus the absolute session limit."""

    def authenticate(self, request: Any) -> tuple[Any, Any] | None:
        result = super().authenticate(request)
        if result is None:
            return None

        http_request = request._request
        issued_at = session_issued_at(http_request)
        if issued_at is None:
            # Sessions created outside the API (for example by an admin tool) start counting now.
            mark_session_issued(http_request)
            return result

        age = timezone.now().timestamp() - issued_at
        if age > settings.SESSION_ABSOLUTE_MAX_AGE:
            logout(http_request)
            raise exceptions.AuthenticationFailed("Your session has expired. Please log in again.")
        return result


class SessionAuthenticationScheme(OpenApiAuthenticationExtension):
    """Tells OpenAPI that this class authenticates with the session cookie."""

    target_class = "apps.accounts.authentication.SessionAuthentication"
    name = "sessionCookieAuth"

    def get_security_definition(self, auto_schema: Any) -> dict[str, Any]:
        return {"type": "apiKey", "in": "cookie", "name": settings.SESSION_COOKIE_NAME}

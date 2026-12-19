"""Google sign-in (OpenID Connect authorization-code flow), using only the standard library.

Configuration: GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET and GOOGLE_REDIRECT_URI (see config/env.py).
Until the first two are set, the endpoints answer 503 `provider_not_configured`.

Flow: /auth/google/ redirects to Google with a random `state` stored in a signed HttpOnly
cookie. Google returns to /auth/google/callback/ with a code. The server checks `state`,
exchanges the code for an access token, reads the verified email from the userinfo
endpoint, then signs the user in. Tests replace the network calls below; no real Google
request is made in the test suite.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

from django.conf import settings

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"  # noqa: S105 - endpoint URL, not a secret
USERINFO_URL = "https://openidconnect.googleapis.com/v1/userinfo"
TIMEOUT_SECONDS = 10


class GoogleOAuthError(Exception):
    """Google rejected the sign-in, or could not be reached."""


def is_configured() -> bool:
    return bool(settings.GOOGLE_CLIENT_ID and settings.GOOGLE_CLIENT_SECRET)


def build_authorize_url(state: str) -> str:
    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state,
        "prompt": "select_account",
    }
    return f"{AUTHORIZE_URL}?{urllib.parse.urlencode(params)}"


def _get_json(request: urllib.request.Request) -> dict[str, Any]:
    try:
        # Fixed https endpoints defined above; never built from user input.
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310
            payload = json.load(response)
    except (urllib.error.URLError, ValueError) as exc:
        raise GoogleOAuthError("Google could not be reached.") from exc
    if not isinstance(payload, dict):
        raise GoogleOAuthError("Unexpected response from Google.")
    return payload


def exchange_code(code: str) -> str:
    """Trade the authorization code for an access token."""
    body = urllib.parse.urlencode(
        {
            "code": code,
            "client_id": settings.GOOGLE_CLIENT_ID,
            "client_secret": settings.GOOGLE_CLIENT_SECRET,
            "redirect_uri": settings.GOOGLE_REDIRECT_URI,
            "grant_type": "authorization_code",
        }
    ).encode()
    request = urllib.request.Request(
        TOKEN_URL,
        data=body,
        method="POST",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    payload = _get_json(request)
    token = payload.get("access_token")
    if not isinstance(token, str) or not token:
        raise GoogleOAuthError("Google did not return an access token.")
    return token


def fetch_userinfo(access_token: str) -> dict[str, Any]:
    """Return the verified profile: email, email_verified, name."""
    request = urllib.request.Request(
        USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"}
    )
    return _get_json(request)

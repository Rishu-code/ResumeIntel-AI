"""Email verification tokens: signed, expiring, and invalid once the email address changes.

Password reset uses Django's `default_token_generator` (one-hour timeout, invalid after the
password changes). Verification links live longer (48 hours) and are idempotent: clicking
an already-used link after verification simply confirms the account is verified.
"""

from __future__ import annotations

import hashlib
from datetime import datetime

from django.conf import settings
from django.core import signing
from django.utils import timezone

from apps.accounts.exceptions import InvalidToken, TokenExpired
from apps.accounts.models import User

SALT = "accounts.email-verification.v1"


def _fingerprint(user: User) -> str:
    # Bound to the email address: changing the address invalidates outstanding links.
    return hashlib.sha256(f"{user.pk}|{user.email}".encode()).hexdigest()[:24]


def make_verification_token(user: User, *, now: datetime | None = None) -> str:
    issued_at = int((now or timezone.now()).timestamp())
    payload = {"uid": str(user.pk), "fp": _fingerprint(user), "iat": issued_at}
    return signing.dumps(payload, salt=SALT, compress=True)


def load_verification_user(token: str, *, now: datetime | None = None) -> User:
    """Return the user a valid, unexpired token belongs to, or raise an AccountError."""
    try:
        payload = signing.loads(token, salt=SALT)
        user = User.objects.get(pk=payload["uid"])
    except (signing.BadSignature, User.DoesNotExist, KeyError, TypeError, ValueError):
        raise InvalidToken() from None

    if payload.get("fp") != _fingerprint(user):
        raise InvalidToken()

    current = int((now or timezone.now()).timestamp())
    if current - int(payload["iat"]) > settings.EMAIL_VERIFICATION_TIMEOUT:
        raise TokenExpired()
    return user

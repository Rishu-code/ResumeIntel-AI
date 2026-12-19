"""Login lockout: a temporary block after repeated failed passwords for one email address.

The counter is keyed by a hash of the email, so it works for addresses that do not exist too
(the response never reveals whether an account exists). The window starts at the first failure
and the lock lasts LOGIN_LOCKOUT_SECONDS. A successful login clears the counter. The per-address
DRF "auth" throttle also limits request volume separately.
"""

from __future__ import annotations

import hashlib

from django.conf import settings
from django.core.cache import cache


def _key(email: str) -> str:
    digest = hashlib.sha256(email.strip().lower().encode()).hexdigest()
    return f"accounts:login-failures:{digest}"


def is_locked(email: str) -> bool:
    failures = cache.get(_key(email), 0)
    return int(failures) >= settings.LOGIN_LOCKOUT_ATTEMPTS


def record_failure(email: str) -> None:
    key = _key(email)
    cache.add(key, 0, timeout=settings.LOGIN_LOCKOUT_SECONDS)
    try:
        cache.incr(key)
    except ValueError:  # the key expired between add and incr
        cache.set(key, 1, timeout=settings.LOGIN_LOCKOUT_SECONDS)


def clear(email: str) -> None:
    cache.delete(_key(email))

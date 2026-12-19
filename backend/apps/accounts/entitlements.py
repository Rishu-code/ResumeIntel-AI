"""Subscription entitlements: which plan an account is on.

Plans (guest, free, pro, premium) describe what features a person can use. They come from
apps.subscriptions and are kept separate from administrative roles (User.admin_role), which
only grant administrative actions. Never grant plan features from an admin role or the reverse.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth.models import AnonymousUser

from apps.subscriptions.models import Subscription

GUEST = "guest"
FREE = "free"


def plan_for(user: Any) -> str:
    """Return the plan name for a request user. Anonymous requests are guests."""
    if user is None or isinstance(user, AnonymousUser) or not user.is_authenticated:
        return GUEST
    subscription = (
        Subscription.objects.filter(owner=user, status=Subscription.Status.ACTIVE)
        .order_by("-created_at")
        .first()
    )
    return subscription.plan if subscription else FREE

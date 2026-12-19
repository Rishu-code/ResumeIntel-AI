"""Account workflows. Each one runs in a single transaction and writes an audit entry."""

from __future__ import annotations

from django.db import transaction

from apps.accounts.models import User, UserProfile
from core.audit import record


@transaction.atomic
def register_user(*, email: str, password: str, display_name: str = "") -> User:
    user = User.objects.create_user(email=email, password=password)
    UserProfile.objects.create(user=user, display_name=display_name)
    record("account.registered", actor=user, obj=user)
    return user

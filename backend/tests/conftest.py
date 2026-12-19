"""Shared fixtures. Every test gets a clean cache so throttle counters never leak between tests."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from django.core.cache import cache
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.models import User, UserProfile
from apps.resumes.models import Resume, ResumeVersion

PASSWORD = "correct-horse-battery-9"  # test-only credential


@pytest.fixture(autouse=True)
def _clear_cache() -> None:
    cache.clear()


@pytest.fixture
def make_user(db: Any) -> Callable[..., User]:
    def _make(email: str) -> User:
        user = User.objects.create_user(email=email, password=PASSWORD)
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        UserProfile.objects.create(user=user, display_name=email.split("@")[0])
        return user

    return _make


@pytest.fixture
def user_a(make_user: Callable[..., User]) -> User:
    return make_user("alice@example.test")


@pytest.fixture
def user_b(make_user: Callable[..., User]) -> User:
    return make_user("bob@example.test")


@pytest.fixture
def client_a(user_a: User) -> APIClient:
    client = APIClient()
    client.force_login(user_a)
    return client


@pytest.fixture
def client_b(user_b: User) -> APIClient:
    client = APIClient()
    client.force_login(user_b)
    return client


@pytest.fixture
def anon_client() -> APIClient:
    return APIClient()


@pytest.fixture
def resume_a(user_a: User) -> Resume:
    return Resume.objects.create(owner=user_a, title="Alice resume")


@pytest.fixture
def version_a(resume_a: Resume, user_a: User) -> ResumeVersion:
    return ResumeVersion.objects.create(
        resume=resume_a,
        version_number=1,
        source=ResumeVersion.Source.PASTED_TEXT,
        content_text="Alice's private resume text.",
        created_by=user_a,
    )

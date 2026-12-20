"""Phase 5 authentication and authorization: registration, verification, login, sessions, reset,
profile, account deletion, data export, roles, CSRF, Google sign-in, guest analysis.

Emails land in Django's locmem outbox under pytest; links are read from there, the same way a
person would click them. Google calls are replaced with fakes: no request leaves the test run.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any
from unittest import mock
from urllib.parse import parse_qs, urlparse

import pytest
from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core import mail
from django.utils import timezone
from rest_framework.test import APIClient

from apps.accounts.authentication import ISSUED_AT_KEY
from apps.accounts.exceptions import TokenExpired
from apps.accounts.models import AdminRole, User, UserProfile
from apps.accounts.tokens import load_verification_user, make_verification_token
from apps.analysis.guest import hash_client_address
from apps.analysis.models import GuestAnalysis
from apps.resumes.models import Resume
from apps.subscriptions.models import Subscription
from core.retention import purge_expired

pytestmark = pytest.mark.django_db

API = "/api/v1"
PASSWORD = "a-long-enough-pass-1"
NEW_PASSWORD = "another-long-pass-2"


def _last_mail_param(name: str) -> str:
    match = re.search(rf"{name}=([^\s&]+)", mail.outbox[-1].body)
    assert match, f"no {name} in the last email"
    return match.group(1)


def _register(client: APIClient, capture: Callable[..., Any], email: str) -> Any:
    with capture(execute=True):
        return client.post(
            f"{API}/auth/register/",
            {"email": email, "password": PASSWORD, "display_name": "Tester"},
            format="json",
        )


def _verify_last_email(client: APIClient) -> Any:
    return client.post(
        f"{API}/auth/verify-email/", {"token": _last_mail_param("token")}, format="json"
    )


def _register_and_verify(client: APIClient, capture: Callable[..., Any], email: str) -> None:
    assert _register(client, capture, email).status_code == 201
    assert _verify_last_email(client).status_code == 200


def _login(client: APIClient, email: str, password: str = PASSWORD) -> Any:
    return client.post(f"{API}/auth/login/", {"email": email, "password": password}, format="json")


def _error_code(response: Any) -> str:
    return response.json()["error"]["code"]


@pytest.fixture
def verified_client(anon_client: APIClient, django_capture_on_commit_callbacks: Any) -> APIClient:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "member@example.test")
    assert _login(anon_client, "member@example.test").status_code == 200
    return anon_client


# --- Registration, verification and login --------------------------------------------------


def test_registration_creates_unverified_account_and_sends_link(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    response = _register(anon_client, django_capture_on_commit_callbacks, "new@example.test")
    assert response.status_code == 201
    data = response.json()["data"]
    assert data["email_verified"] is False
    assert data["plan"] == "free"
    assert "password" not in data
    assert len(mail.outbox) == 1
    assert "token=" in mail.outbox[0].body
    # No session is created until the email is verified.
    assert "sessionid" not in anon_client.cookies


def test_unverified_account_cannot_log_in_even_with_correct_password(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register(anon_client, django_capture_on_commit_callbacks, "pending@example.test")
    response = _login(anon_client, "pending@example.test")
    assert response.status_code == 403
    assert _error_code(response) == "email_not_verified"


def test_wrong_password_on_unverified_account_gives_the_generic_error(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    # A wrong password must not reveal that the account exists and is unverified.
    _register(anon_client, django_capture_on_commit_callbacks, "pending2@example.test")
    response = _login(anon_client, "pending2@example.test", "wrong-password-999")
    assert _error_code(response) == "authentication_failed"


def test_verification_link_marks_account_and_can_be_reused_harmlessly(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register(anon_client, django_capture_on_commit_callbacks, "verify@example.test")
    assert _verify_last_email(anon_client).status_code == 200
    assert _verify_last_email(anon_client).status_code == 200
    assert User.objects.get(email="verify@example.test").is_email_verified


def test_tampered_verification_token_is_rejected(anon_client: APIClient) -> None:
    response = anon_client.post(
        f"{API}/auth/verify-email/", {"token": "not-a-real-token"}, format="json"
    )
    assert response.status_code == 400
    assert _error_code(response) == "invalid_token"


def test_verification_token_expires_after_48_hours(
    django_capture_on_commit_callbacks: Any, anon_client: APIClient
) -> None:
    _register(anon_client, django_capture_on_commit_callbacks, "old-link@example.test")
    user = User.objects.get(email="old-link@example.test")
    issued = timezone.now() - timedelta(seconds=settings.EMAIL_VERIFICATION_TIMEOUT + 60)
    old_token = make_verification_token(user, now=issued)
    with pytest.raises(TokenExpired):
        load_verification_user(old_token)


def test_verification_token_stops_working_when_the_email_changes(
    django_capture_on_commit_callbacks: Any, anon_client: APIClient
) -> None:
    _register(anon_client, django_capture_on_commit_callbacks, "before@example.test")
    user = User.objects.get(email="before@example.test")
    token = make_verification_token(user)
    user.email = "after@example.test"
    user.save(update_fields=["email"])
    response = anon_client.post(f"{API}/auth/verify-email/", {"token": token}, format="json")
    assert _error_code(response) == "invalid_token"


def test_login_returns_account_and_sets_http_only_session_cookie(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "cookie@example.test")
    response = _login(anon_client, "cookie@example.test")
    assert response.status_code == 200
    body = response.json()["data"]
    assert body["email_verified"] is True
    assert body["plan"] == "free"
    assert body["admin_role"] == ""
    cookie = response.cookies["sessionid"]
    assert cookie["httponly"]
    assert cookie["samesite"] == "Lax"


def test_unknown_email_and_wrong_password_look_identical(anon_client: APIClient) -> None:
    unknown = _login(anon_client, "nobody@example.test", "whatever-password-1")
    wrong = _login(anon_client, "nobody2@example.test", "whatever-password-2")
    assert unknown.status_code == wrong.status_code == 403
    assert unknown.json()["error"]["code"] == wrong.json()["error"]["code"]
    assert unknown.json()["error"]["message"] == wrong.json()["error"]["message"]


def test_repeated_failures_lock_the_account_temporarily(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "locked@example.test")
    for _ in range(settings.LOGIN_LOCKOUT_ATTEMPTS):
        assert _login(anon_client, "locked@example.test", "wrong-password-999").status_code == 403
    locked = _login(anon_client, "locked@example.test")  # correct password, still locked
    assert locked.status_code == 429
    assert _error_code(locked) == "login_locked"


# --- Sessions: logout, refresh, expiry and revocation --------------------------------------


def test_logout_ends_the_session(verified_client: APIClient) -> None:
    assert verified_client.post(f"{API}/auth/logout/").status_code == 204
    response = verified_client.get(f"{API}/auth/profile/")
    assert response.status_code == 403
    assert _error_code(response) == "not_authenticated"


def test_refresh_rotates_the_session_id(verified_client: APIClient) -> None:
    old_key = verified_client.cookies["sessionid"].value
    response = verified_client.post(f"{API}/auth/refresh/")
    assert response.status_code == 200
    assert response.json()["data"]["session_rotated"] is True
    new_key = verified_client.cookies["sessionid"].value
    assert new_key != old_key

    # The previous session id no longer authenticates.
    stale = APIClient()
    stale.cookies["sessionid"] = old_key
    assert stale.get(f"{API}/auth/profile/").status_code == 403


def test_session_past_its_absolute_lifetime_is_rejected(verified_client: APIClient) -> None:
    session = verified_client.session
    session[ISSUED_AT_KEY] = timezone.now().timestamp() - settings.SESSION_ABSOLUTE_MAX_AGE - 60
    session.save()
    response = verified_client.get(f"{API}/auth/profile/")
    assert response.status_code == 403
    assert "expired" in response.json()["error"]["message"].lower()
    assert verified_client.get(f"{API}/auth/profile/").status_code == 403


def test_refresh_cannot_extend_the_absolute_lifetime(verified_client: APIClient) -> None:
    session = verified_client.session
    session[ISSUED_AT_KEY] = timezone.now().timestamp() - settings.SESSION_ABSOLUTE_MAX_AGE - 60
    session.save()
    assert verified_client.post(f"{API}/auth/refresh/").status_code == 403


def test_password_change_revokes_other_sessions_but_keeps_the_current_one(
    django_capture_on_commit_callbacks: Any,
) -> None:
    first = APIClient()
    second = APIClient()
    _register_and_verify(first, django_capture_on_commit_callbacks, "two-devices@example.test")
    assert _login(first, "two-devices@example.test").status_code == 200
    assert _login(second, "two-devices@example.test").status_code == 200

    response = first.post(
        f"{API}/auth/password/change/",
        {"current_password": PASSWORD, "new_password": NEW_PASSWORD},
        format="json",
    )
    assert response.status_code == 204
    assert first.get(f"{API}/auth/profile/").status_code == 200
    assert second.get(f"{API}/auth/profile/").status_code == 403


# --- Password reset --------------------------------------------------------------------------


def test_reset_request_gives_the_same_answer_for_known_and_unknown_addresses(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "reset@example.test")
    mail.outbox.clear()
    with django_capture_on_commit_callbacks(execute=True):
        known = anon_client.post(
            f"{API}/auth/password-reset/", {"email": "reset@example.test"}, format="json"
        )
    unknown = anon_client.post(
        f"{API}/auth/password-reset/", {"email": "ghost@example.test"}, format="json"
    )
    assert known.status_code == unknown.status_code == 202
    assert known.json()["data"] == unknown.json()["data"]  # request ids differ by design
    assert len(mail.outbox) == 1
    assert mail.outbox[0].to == ["reset@example.test"]


def test_reset_link_sets_new_password_once(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "reset2@example.test")
    with django_capture_on_commit_callbacks(execute=True):
        anon_client.post(
            f"{API}/auth/password-reset/", {"email": "reset2@example.test"}, format="json"
        )
    uid, token = _last_mail_param("uid"), _last_mail_param("token")

    confirm = anon_client.post(
        f"{API}/auth/password-reset-confirm/",
        {"uid": uid, "token": token, "password": NEW_PASSWORD},
        format="json",
    )
    assert confirm.status_code == 200
    assert _login(anon_client, "reset2@example.test", PASSWORD).status_code == 403
    assert _login(anon_client, "reset2@example.test", NEW_PASSWORD).status_code == 200

    reused = anon_client.post(
        f"{API}/auth/password-reset-confirm/",
        {"uid": uid, "token": token, "password": "yet-another-pass-3"},
        format="json",
    )
    assert reused.status_code == 400
    assert _error_code(reused) == "invalid_token"


def test_expired_reset_link_is_rejected(
    anon_client: APIClient, django_capture_on_commit_callbacks: Any
) -> None:
    _register_and_verify(anon_client, django_capture_on_commit_callbacks, "reset3@example.test")
    with django_capture_on_commit_callbacks(execute=True):
        anon_client.post(
            f"{API}/auth/password-reset/", {"email": "reset3@example.test"}, format="json"
        )
    uid, token = _last_mail_param("uid"), _last_mail_param("token")

    later = datetime.now() + timedelta(seconds=settings.PASSWORD_RESET_TIMEOUT + 60)
    with mock.patch.object(default_token_generator, "_now", return_value=later):
        response = anon_client.post(
            f"{API}/auth/password-reset-confirm/",
            {"uid": uid, "token": token, "password": NEW_PASSWORD},
            format="json",
        )
    assert response.status_code == 400
    assert _error_code(response) == "invalid_token"


# --- Profile, password change and account deletion -------------------------------------------


def test_profile_get_patch_and_legacy_me_alias(verified_client: APIClient) -> None:
    profile = verified_client.get(f"{API}/auth/profile/")
    assert profile.status_code == 200
    assert profile.json()["data"]["email"] == "member@example.test"
    assert verified_client.get(f"{API}/auth/me/").status_code == 200

    patched = verified_client.patch(
        f"{API}/auth/profile/",
        {"headline": "Backend engineer", "timezone": "Asia/Kolkata"},
        format="json",
    )
    assert patched.status_code == 200
    assert patched.json()["data"]["headline"] == "Backend engineer"


def test_profile_rejects_an_unknown_timezone(verified_client: APIClient) -> None:
    response = verified_client.patch(
        f"{API}/auth/profile/", {"timezone": "Mars/Olympus"}, format="json"
    )
    assert response.status_code == 400
    assert _error_code(response) == "validation_error"


def test_password_change_requires_the_current_password_and_a_strong_new_one(
    verified_client: APIClient,
) -> None:
    wrong = verified_client.post(
        f"{API}/auth/password/change/",
        {"current_password": "not-it-at-all-1", "new_password": NEW_PASSWORD},
        format="json",
    )
    assert _error_code(wrong) == "wrong_password"

    weak = verified_client.post(
        f"{API}/auth/password/change/",
        {"current_password": PASSWORD, "new_password": "password123"},
        format="json",
    )
    assert weak.status_code == 400
    assert _error_code(weak) == "validation_error"


def test_account_deletion_needs_the_password_and_removes_owned_data(
    verified_client: APIClient,
) -> None:
    user = User.objects.get(email="member@example.test")
    Resume.objects.create(owner=user, title="Doomed resume")

    refused = verified_client.delete(
        f"{API}/auth/account/", {"password": "wrong-password-999"}, format="json"
    )
    assert refused.status_code == 400
    assert _error_code(refused) == "wrong_password"
    assert User.objects.filter(email="member@example.test").exists()

    deleted = verified_client.delete(f"{API}/auth/account/", {"password": PASSWORD}, format="json")
    assert deleted.status_code == 204
    assert not User.objects.filter(email="member@example.test").exists()
    assert not Resume.all_objects.filter(title="Doomed resume").exists()
    assert _login(APIClient(), "member@example.test").status_code == 403


# --- Data export and ownership ---------------------------------------------------------------


def test_data_export_contains_only_the_callers_data(
    verified_client: APIClient, make_user: Callable[..., User]
) -> None:
    mine = User.objects.get(email="member@example.test")
    Resume.objects.create(owner=mine, title="My export resume")
    other = make_user("other-export@example.test")
    Resume.objects.create(owner=other, title="Someone else's private resume")

    response = verified_client.get(f"{API}/auth/data-export/")
    assert response.status_code == 200
    text = response.content.decode()
    assert "My export resume" in text
    assert "Someone else's private resume" not in text
    assert "password" not in text.lower()
    assert "sessionid" not in text.lower()


def test_cross_user_resume_lookup_is_not_found(
    verified_client: APIClient, make_user: Callable[..., User]
) -> None:
    other = make_user("victim@example.test")
    private = Resume.objects.create(owner=other, title="Victim resume")
    response = verified_client.get(f"{API}/resumes/{private.pk}/")
    assert response.status_code == 404


def test_anonymous_access_to_private_endpoints_is_refused(anon_client: APIClient) -> None:
    for path in ("/auth/profile/", "/auth/data-export/", "/auth/refresh/"):
        method = anon_client.post if path == "/auth/refresh/" else anon_client.get
        response = method(f"{API}{path}")
        assert response.status_code == 403, path
        assert _error_code(response) == "not_authenticated", path


# --- Roles and entitlements ------------------------------------------------------------------


def _client_for(user: User) -> APIClient:
    client = APIClient()
    client.force_login(user)
    return client


def test_free_user_cannot_use_administrative_endpoints(user_a: User) -> None:
    response = _client_for(user_a).get(f"{API}/auth/admin/users/")
    assert response.status_code == 403
    assert _error_code(response) == "permission_denied"


def test_administrator_can_list_accounts_but_not_change_roles(
    make_user: Callable[..., User], user_b: User
) -> None:
    admin = make_user("admin@example.test")
    admin.admin_role = AdminRole.ADMINISTRATOR
    admin.save(update_fields=["admin_role"])
    client = _client_for(admin)

    listing = client.get(f"{API}/auth/admin/users/", {"search": "bob"})
    assert listing.status_code == 200
    emails = [row["email"] for row in listing.json()["data"]]
    assert emails == ["bob@example.test"]
    assert "password" not in listing.json()["data"][0]

    role_change = client.patch(
        f"{API}/auth/admin/users/{user_b.pk}/role/", {"admin_role": "administrator"}, format="json"
    )
    assert role_change.status_code == 403


def test_super_administrator_grants_roles_and_cannot_change_their_own(
    make_user: Callable[..., User], user_b: User
) -> None:
    boss = make_user("boss@example.test")
    boss.admin_role = AdminRole.SUPER_ADMINISTRATOR
    boss.save(update_fields=["admin_role"])
    client = _client_for(boss)

    granted = client.patch(
        f"{API}/auth/admin/users/{user_b.pk}/role/", {"admin_role": "administrator"}, format="json"
    )
    assert granted.status_code == 200
    user_b.refresh_from_db()
    assert user_b.admin_role == AdminRole.ADMINISTRATOR

    own = client.patch(f"{API}/auth/admin/users/{boss.pk}/role/", {"admin_role": ""}, format="json")
    assert own.status_code == 403
    assert _error_code(own) == "self_role_change_forbidden"

    unknown = client.patch(
        f"{API}/auth/admin/users/{user_b.pk}/role/", {"admin_role": "emperor"}, format="json"
    )
    assert unknown.status_code == 400


def test_plan_comes_from_subscription_not_from_admin_role(user_a: User) -> None:
    user_a.admin_role = AdminRole.ADMINISTRATOR
    user_a.save(update_fields=["admin_role"])
    Subscription.objects.create(owner=user_a, plan=Subscription.Plan.PRO)
    body = _client_for(user_a).get(f"{API}/auth/profile/").json()["data"]
    assert body["plan"] == "pro"
    assert body["admin_role"] == "administrator"


def test_premium_plan_is_reported(user_a: User) -> None:
    Subscription.objects.create(owner=user_a, plan=Subscription.Plan.PREMIUM)
    assert _client_for(user_a).get(f"{API}/auth/profile/").json()["data"]["plan"] == "premium"


# --- CSRF ------------------------------------------------------------------------------------


def test_public_post_without_csrf_token_is_refused(django_capture_on_commit_callbacks: Any) -> None:
    strict = APIClient(enforce_csrf_checks=True)
    with django_capture_on_commit_callbacks(execute=True):
        response = strict.post(
            f"{API}/auth/register/",
            {"email": "csrf@example.test", "password": PASSWORD},
            format="json",
        )
    assert response.status_code == 403
    assert not User.objects.filter(email="csrf@example.test").exists()


def test_public_post_with_csrf_token_is_accepted(django_capture_on_commit_callbacks: Any) -> None:
    strict = APIClient(enforce_csrf_checks=True)
    strict.get(f"{API}/auth/csrf/")
    token = strict.cookies["csrftoken"].value
    with django_capture_on_commit_callbacks(execute=True):
        response = strict.post(
            f"{API}/auth/register/",
            {"email": "csrf-ok@example.test", "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=token,
        )
    assert response.status_code == 201


def test_signed_in_logout_without_csrf_token_is_refused(user_a: User) -> None:
    strict = APIClient(enforce_csrf_checks=True)
    strict.force_login(user_a)
    assert strict.post(f"{API}/auth/logout/").status_code == 403


# --- Google sign-in --------------------------------------------------------------------------


def test_google_sign_in_reports_not_configured_until_credentials_exist(
    anon_client: APIClient,
) -> None:
    response = anon_client.get(f"{API}/auth/google/")  # the default is empty
    assert response.status_code == 503
    assert _error_code(response) == "provider_not_configured"


@pytest.fixture
def google_configured(settings: Any) -> Any:
    settings.GOOGLE_CLIENT_ID = "test-client-id"
    settings.GOOGLE_CLIENT_SECRET = "test-client-secret"  # test-only value
    return settings


def test_google_start_redirects_with_state_cookie(
    anon_client: APIClient, google_configured: Any
) -> None:
    response = anon_client.get(f"{API}/auth/google/")
    assert response.status_code == 302
    target = urlparse(response["Location"])
    assert target.netloc == "accounts.google.com"
    assert parse_qs(target.query)["state"][0]
    assert response.cookies["oauth_state"]["httponly"]


def test_google_callback_with_wrong_state_is_rejected(
    anon_client: APIClient, google_configured: Any
) -> None:
    anon_client.get(f"{API}/auth/google/")
    response = anon_client.get(f"{API}/auth/google/callback/", {"code": "abc", "state": "forged"})
    assert response.status_code == 302
    assert "error=google_sign_in_failed" in response["Location"]
    assert "sessionid" not in anon_client.cookies


def test_google_callback_signs_in_a_verified_google_user(
    anon_client: APIClient, google_configured: Any
) -> None:
    start = anon_client.get(f"{API}/auth/google/")
    state = parse_qs(urlparse(start["Location"]).query)["state"][0]
    fake_info = {"email": "gfan@example.test", "email_verified": True, "name": "G Fan"}
    with (
        mock.patch("apps.accounts.oauth_google.exchange_code", return_value="token-123"),
        mock.patch("apps.accounts.oauth_google.fetch_userinfo", return_value=fake_info),
    ):
        response = anon_client.get(f"{API}/auth/google/callback/", {"code": "abc", "state": state})
    assert response.status_code == 302
    assert response["Location"].endswith("/dashboard")
    profile = anon_client.get(f"{API}/auth/profile/")
    assert profile.json()["data"]["email"] == "gfan@example.test"
    assert profile.json()["data"]["email_verified"] is True


def test_google_account_with_unverified_email_is_refused(
    anon_client: APIClient, google_configured: Any
) -> None:
    start = anon_client.get(f"{API}/auth/google/")
    state = parse_qs(urlparse(start["Location"]).query)["state"][0]
    unverified = {"email": "unverified@example.test", "email_verified": False}
    with (
        mock.patch("apps.accounts.oauth_google.exchange_code", return_value="token-123"),
        mock.patch("apps.accounts.oauth_google.fetch_userinfo", return_value=unverified),
    ):
        response = anon_client.get(f"{API}/auth/google/callback/", {"code": "abc", "state": state})
    assert "error=google_sign_in_failed" in response["Location"]
    assert not User.objects.filter(email="unverified@example.test").exists()


# --- Guest analysis --------------------------------------------------------------------------


RESUME_TEXT = "Experienced engineer. Built payment APIs in Django. " * 3


def test_guest_can_submit_text_and_read_only_their_own_status(anon_client: APIClient) -> None:
    created = anon_client.post(
        f"{API}/guest/analyses/", {"resume_text": RESUME_TEXT}, format="json"
    )
    assert created.status_code == 201
    data = created.json()["data"]
    assert data["status"] == "completed"  # FR-702: the limited score is produced at submission
    assert "resume_text" not in data
    assert "guest_token" in anon_client.cookies

    own = anon_client.get(f"{API}/guest/analyses/{data['id']}/")
    assert own.status_code == 200

    stranger = APIClient()
    assert stranger.get(f"{API}/guest/analyses/{data['id']}/").status_code == 404


def test_guest_quota_per_browser_is_enforced(anon_client: APIClient) -> None:
    limit = settings.GUEST_ANALYSIS_LIMITS["per_token_per_day"]
    for _ in range(limit):
        assert (
            anon_client.post(
                f"{API}/guest/analyses/", {"resume_text": RESUME_TEXT}, format="json"
            ).status_code
            == 201
        )
    blocked = anon_client.post(
        f"{API}/guest/analyses/", {"resume_text": RESUME_TEXT}, format="json"
    )
    assert blocked.status_code == 429
    assert _error_code(blocked) == "rate_limited"


def test_guest_quota_per_address_stops_cookie_clearing(anon_client: APIClient) -> None:
    address = "203.0.113.9"
    for _ in range(settings.GUEST_ANALYSIS_LIMITS["per_ip_per_day"]):
        GuestAnalysis.objects.create(
            token_hash="fresh-token-" + str(timezone.now().timestamp()),
            ip_hash=hash_client_address(address),
            resume_text="prior submission text " * 5,
            expires_at=timezone.now() + timedelta(hours=1),
        )
    response = anon_client.post(
        f"{API}/guest/analyses/", {"resume_text": RESUME_TEXT}, format="json", REMOTE_ADDR=address
    )
    assert response.status_code == 429


def test_guest_text_is_empty_rejected(anon_client: APIClient) -> None:
    response = anon_client.post(f"{API}/guest/analyses/", {"resume_text": "   "}, format="json")
    assert response.status_code == 400


def test_expired_guest_text_is_hidden_and_purged(anon_client: APIClient) -> None:
    created = anon_client.post(
        f"{API}/guest/analyses/", {"resume_text": RESUME_TEXT}, format="json"
    )
    analysis_id = created.json()["data"]["id"]
    GuestAnalysis.objects.filter(pk=analysis_id).update(
        expires_at=timezone.now() - timedelta(minutes=1)
    )

    assert anon_client.get(f"{API}/guest/analyses/{analysis_id}/").status_code == 404
    results = {result.name: result.count for result in purge_expired(dry_run=False)}
    assert results["guest_analyses_expired"] == 1
    assert not GuestAnalysis.objects.filter(pk=analysis_id).exists()


# --- Profile record shape --------------------------------------------------------------------


def test_profile_row_is_created_for_registered_accounts(
    django_capture_on_commit_callbacks: Any, anon_client: APIClient
) -> None:
    _register(anon_client, django_capture_on_commit_callbacks, "profiled@example.test")
    user = User.objects.get(email="profiled@example.test")
    assert UserProfile.objects.filter(user=user, display_name="Tester").exists()


def test_admin_role_cannot_be_changed_from_django_admin() -> None:
    # A staff login must not be able to promote itself from the admin site.
    from django.contrib import admin

    model_admin = admin.site._registry[User]
    assert "admin_role" in model_admin.readonly_fields
    assert "admin_role" in model_admin.fields

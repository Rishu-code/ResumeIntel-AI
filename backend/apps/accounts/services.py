"""Account workflows. Each one runs in a single transaction and writes an audit entry.

Emails are sent with `transaction.on_commit`, so a link is never mailed for a row that
rolled back. Anything that revokes sessions does so through Django's session auth hash:
changing a password invalidates every other session for that account.
"""

from __future__ import annotations

from typing import Any

from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.utils import timezone
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework import serializers as drf_serializers

from apps.accounts import emails
from apps.accounts.exceptions import (
    InvalidToken,
    SelfRoleChangeForbidden,
    WrongCurrentPassword,
)
from apps.accounts.models import AdminRole, User, UserProfile
from apps.accounts.oauth_google import GoogleOAuthError
from apps.accounts.tokens import load_verification_user, make_verification_token
from core.audit import record


def _check_password_strength(password: str, user: User) -> None:
    try:
        validate_password(password, user=user)
    except DjangoValidationError as exc:
        raise drf_serializers.ValidationError({"password": list(exc.messages)}) from exc


@transaction.atomic
def register_user(*, email: str, password: str, display_name: str = "") -> User:
    """Create an unverified account and mail a verification link. No login until verified."""
    user = User.objects.create_user(email=email, password=password)
    UserProfile.objects.create(user=user, display_name=display_name)
    record("account.registered", actor=user, obj=user)
    token = make_verification_token(user)
    transaction.on_commit(lambda: emails.send_verification_email(user, token))
    return user


@transaction.atomic
def verify_email(*, token: str, now: Any = None) -> User:
    """Mark the account verified. Repeating a valid link is harmless."""
    user = load_verification_user(token, now=now)
    if user.email_verified_at is None:
        user.email_verified_at = now or timezone.now()
        user.save(update_fields=["email_verified_at", "updated_at"])
        record("account.email_verified", actor=user, obj=user)
    return user


def request_verification_email(*, email: str) -> None:
    """Re-send the verification link. Silent for unknown or already verified addresses."""
    user = User.objects.filter(
        email=email.strip().lower(), is_active=True, email_verified_at__isnull=True
    ).first()
    if user is None:
        return
    token = make_verification_token(user)
    transaction.on_commit(lambda: emails.send_verification_email(user, token))
    record("account.verification_resent", actor=user, obj=user)


def request_password_reset(*, email: str) -> None:
    """Send a reset link if the account exists. Callers always answer the same way."""
    user = User.objects.filter(email=email.strip().lower(), is_active=True).first()
    if user is None:
        return
    uid = urlsafe_base64_encode(force_bytes(user.pk))
    token = default_token_generator.make_token(user)
    transaction.on_commit(lambda: emails.send_password_reset_email(user, uid, token))
    record("account.password_reset_requested", actor=user, obj=user)


def _user_from_uid(uid: str) -> User | None:
    try:
        pk = urlsafe_base64_decode(uid).decode()
        return User.objects.get(pk=pk)
    except (TypeError, ValueError, OverflowError, UnicodeDecodeError, User.DoesNotExist):
        return None
    except DjangoValidationError:
        return None


@transaction.atomic
def confirm_password_reset(*, uid: str, token: str, password: str) -> User:
    user = _user_from_uid(uid)
    if user is None or not default_token_generator.check_token(user, token):
        # Expired, already used (the password changed) and malformed links look the same here.
        raise InvalidToken("This reset link is invalid or has expired. Request a new one.")
    _check_password_strength(password, user)
    user.set_password(password)  # invalidates every other session for this account
    if user.email_verified_at is None:
        # Following the link proves control of the inbox.
        user.email_verified_at = timezone.now()
    user.save(update_fields=["password", "email_verified_at", "updated_at"])
    record("account.password_reset", actor=user, obj=user)
    return user


@transaction.atomic
def change_password(*, user: User, request: Any, current_password: str, new_password: str) -> None:
    if not user.check_password(current_password):
        raise WrongCurrentPassword()
    _check_password_strength(new_password, user)
    user.set_password(new_password)
    user.save(update_fields=["password", "updated_at"])
    # Keep the current session signed in; every other session is revoked.
    update_session_auth_hash(request, user)
    record("account.password_changed", actor=user, obj=user)


@transaction.atomic
def delete_account(*, user: User, password: str) -> None:
    """Delete the account and everything it owns. Audit entries stay, without the actor."""
    if not user.check_password(password):
        raise WrongCurrentPassword(detail="The password is incorrect.")
    record("account.deleted", actor=user, obj=user)
    user.delete()


@transaction.atomic
def set_admin_role(*, actor: User, target: User, role: str) -> User:
    if actor.pk == target.pk:
        raise SelfRoleChangeForbidden()
    if role not in AdminRole.values:
        raise drf_serializers.ValidationError({"admin_role": ["Unknown role."]})
    previous = target.admin_role
    target.admin_role = role
    target.save(update_fields=["admin_role", "updated_at"])
    record(
        "account.admin_role_changed",
        actor=actor,
        obj=target,
        metadata={"from": previous, "to": role},
    )
    return target


@transaction.atomic
def sign_in_with_google(info: dict[str, Any]) -> User:
    """Find or create the account for a Google identity. Google must vouch for the email."""
    email = str(info.get("email", "")).strip().lower()
    if not email or info.get("email_verified") is not True:
        raise GoogleOAuthError("Google did not return a verified email address.")

    user = User.objects.select_for_update().filter(email=email).first()
    if user is None:
        user = User.objects.create_user(email=email, password=None)  # unusable password
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        UserProfile.objects.create(user=user, display_name=str(info.get("name", ""))[:80])
        record("account.registered", actor=user, obj=user, metadata={"method": "google"})
    elif user.email_verified_at is None:
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at", "updated_at"])

    if not user.is_active:
        raise GoogleOAuthError("This account is disabled.")
    return user

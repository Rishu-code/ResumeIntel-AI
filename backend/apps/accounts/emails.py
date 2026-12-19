"""Account emails: verification and password reset.

Links point at the frontend (FRONTEND_BASE_URL). In development the console email backend
prints them; production must configure SMTP (see config/env.py). Sending failures are logged,
never raised, so a mail outage cannot break registration.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.core.mail import send_mail

from apps.accounts.models import User

logger = logging.getLogger("accounts.email")


def _send(subject: str, body: str, to: str) -> None:
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [to], fail_silently=False)
    except Exception:
        logger.exception("Could not send account email (subject=%s)", subject)


def send_verification_email(user: User, token: str) -> None:
    link = f"{settings.FRONTEND_BASE_URL}/verify-email?token={token}"
    body = (
        "Welcome to ResumeIntel AI.\n\n"
        "Confirm your email address with this link (valid for 48 hours):\n"
        f"{link}\n\n"
        "If you did not create an account, you can ignore this email.\n"
    )
    _send("Verify your ResumeIntel AI email", body, user.email)


def send_password_reset_email(user: User, uid: str, token: str) -> None:
    link = f"{settings.FRONTEND_BASE_URL}/reset-password?uid={uid}&token={token}"
    body = (
        "We received a request to reset your ResumeIntel AI password.\n\n"
        "Choose a new password with this link (valid for one hour):\n"
        f"{link}\n\n"
        "If you did not request this, ignore this email. Your password stays the same.\n"
    )
    _send("Reset your ResumeIntel AI password", body, user.email)

"""Account errors. Each carries an explicit `error_code` so clients can branch on it."""

from __future__ import annotations

from rest_framework import status
from rest_framework.exceptions import APIException


class AccountError(APIException):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The request could not be completed."
    error_code = "invalid_request"


class InvalidToken(AccountError):
    default_detail = "This link is invalid. Request a new one."
    error_code = "invalid_token"


class TokenExpired(AccountError):
    default_detail = "This link has expired. Request a new one."
    error_code = "token_expired"


class EmailNotVerified(AccountError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Verify your email address before logging in."
    error_code = "email_not_verified"


class LoginLocked(AccountError):
    status_code = status.HTTP_429_TOO_MANY_REQUESTS
    default_detail = "Too many failed login attempts. Try again later."
    error_code = "login_locked"


class ProviderNotConfigured(AccountError):
    status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    default_detail = "This sign-in method is not configured on this server."
    error_code = "provider_not_configured"


class SelfRoleChangeForbidden(AccountError):
    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "You cannot change your own administrative role."
    error_code = "self_role_change_forbidden"


class WrongCurrentPassword(AccountError):
    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "The current password is incorrect."
    error_code = "wrong_password"

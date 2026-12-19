"""Reusable field validators. Each one raises django.core.exceptions.ValidationError."""

from __future__ import annotations

import re
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from django.core.exceptions import ValidationError

GITHUB_USERNAME_RE = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?$")
CURRENCY_RE = re.compile(r"^[A-Z]{3}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


def validate_github_username(value: str) -> None:
    if not GITHUB_USERNAME_RE.match(value or ""):
        raise ValidationError("Enter a valid GitHub username.", code="invalid_github_username")


def validate_currency(value: str) -> None:
    if not CURRENCY_RE.match(value or ""):
        raise ValidationError("Use a three-letter ISO 4217 currency code.", code="invalid_currency")


def validate_slug_format(value: str) -> None:
    if not SLUG_RE.match(value or ""):
        raise ValidationError(
            "Use lowercase letters, digits and single hyphens.", code="invalid_slug"
        )


def validate_url_path(value: str) -> None:
    """Site paths must be absolute and must not contain a scheme or a double slash."""
    if not value.startswith("/") or value.startswith("//") or "://" in value:
        raise ValidationError(
            "Enter an absolute path such as /resume-analyzer.", code="invalid_path"
        )


def validate_timezone_name(value: str) -> None:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ValidationError("Enter a valid IANA timezone name.", code="invalid_timezone") from exc


def validate_not_blank_text(value: str) -> None:
    if not value or not value.strip():
        raise ValidationError("This field cannot be blank.", code="blank_text")

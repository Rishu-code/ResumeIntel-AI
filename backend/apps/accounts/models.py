"""Accounts: email-based user, profile and the append-only audit log."""

from __future__ import annotations

import uuid
from typing import Any

from django.conf import settings
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import MaxLengthValidator
from django.db import models

from core.models import AppendOnlyMixin, TimeStampedModel, UUIDModel
from core.validators import validate_timezone_name


class UserManager(BaseUserManager["User"]):
    use_in_migrations = True

    def _create(self, email: str, password: str | None, **extra: Any) -> User:
        if not email:
            raise ValueError("An email address is required.")
        user = self.model(email=self.normalize_email(email).lower(), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email: str, password: str | None = None, **extra: Any) -> User:
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, **extra)

    def create_superuser(self, email: str, password: str | None = None, **extra: Any) -> User:
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        if not extra["is_staff"] or not extra["is_superuser"]:
            raise ValueError("Superusers must have is_staff and is_superuser set.")
        return self._create(email, password, **extra)


class AdminRole(models.TextChoices):
    """Administrative permissions. Separate from subscription plans (see entitlements)."""

    NONE = "", "None"
    ADMINISTRATOR = "administrator", "Administrator"
    SUPER_ADMINISTRATOR = "super_administrator", "Super administrator"


class User(AbstractUser):
    """Account identified by email. The primary key is a UUID.

    Guests are anonymous requests and have no row. Free, Pro and Premium are subscription
    plans (apps.subscriptions). Administrator roles live in `admin_role`; they grant
    administrative actions only, never plan features.
    """

    username = None  # type: ignore[assignment]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField("email address", unique=True)
    email_verified_at = models.DateTimeField(null=True, blank=True)
    admin_role = models.CharField(
        max_length=32, choices=AdminRole.choices, blank=True, default=AdminRole.NONE
    )
    updated_at = models.DateTimeField(auto_now=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS: list[str] = []

    objects = UserManager()

    class Meta:
        ordering = ["-date_joined"]

    def __str__(self) -> str:
        return self.email

    @property
    def is_email_verified(self) -> bool:
        return self.email_verified_at is not None

    @property
    def is_administrator(self) -> bool:
        return self.admin_role in (AdminRole.ADMINISTRATOR, AdminRole.SUPER_ADMINISTRATOR)

    @property
    def is_super_administrator(self) -> bool:
        return self.admin_role == AdminRole.SUPER_ADMINISTRATOR or self.is_superuser


class UserProfile(TimeStampedModel):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    display_name = models.CharField(max_length=80, blank=True)
    headline = models.CharField(max_length=120, blank=True)
    location = models.CharField(max_length=120, blank=True)
    timezone = models.CharField(max_length=64, default="UTC", validators=[validate_timezone_name])
    locale = models.CharField(max_length=16, default="en")
    marketing_opt_in = models.BooleanField(default=False)

    def __str__(self) -> str:
        return f"Profile of {self.user_id}"


class AuditLog(AppendOnlyMixin, UUIDModel):
    """Who did what, and when. Metadata must never contain resume or message content."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="audit_logs",
    )
    action = models.CharField(max_length=64, db_index=True)
    object_type = models.CharField(max_length=64, blank=True)
    object_id = models.CharField(max_length=64, blank=True)
    metadata = models.JSONField(default=dict, blank=True, validators=[MaxLengthValidator(50)])
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [models.Index(fields=["actor", "created_at"], name="audit_actor_created_idx")]

    def __str__(self) -> str:
        return f"{self.action} at {self.created_at:%Y-%m-%d %H:%M}"

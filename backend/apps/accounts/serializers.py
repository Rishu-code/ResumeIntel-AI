from __future__ import annotations

from typing import Any

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from apps.accounts.entitlements import plan_for
from apps.accounts.models import AdminRole, User, UserProfile
from core.validators import validate_timezone_name

PROFILE_FIELDS = ["display_name", "headline", "location", "timezone", "locale", "marketing_opt_in"]
PASSWORD_MIN_LENGTH = 10
PASSWORD_MAX_LENGTH = 128


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(
        write_only=True, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )
    display_name = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_email(self, value: str) -> str:
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        candidate = User(email=attrs["email"])
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)}) from exc
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, max_length=PASSWORD_MAX_LENGTH)


class VerifyEmailSerializer(serializers.Serializer):
    token = serializers.CharField(max_length=2048)


class EmailOnlySerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)


class PasswordResetConfirmSerializer(serializers.Serializer):
    uid = serializers.CharField(max_length=128)
    token = serializers.CharField(max_length=256)
    password = serializers.CharField(
        write_only=True, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )


class PasswordChangeSerializer(serializers.Serializer):
    current_password = serializers.CharField(write_only=True, max_length=PASSWORD_MAX_LENGTH)
    new_password = serializers.CharField(
        write_only=True, min_length=PASSWORD_MIN_LENGTH, max_length=PASSWORD_MAX_LENGTH
    )


class AccountDeleteSerializer(serializers.Serializer):
    password = serializers.CharField(write_only=True, max_length=PASSWORD_MAX_LENGTH)


class AccountSerializer(serializers.ModelSerializer):
    """Read model for the signed-in user: identity, verification, plan, admin role, profile."""

    display_name = serializers.CharField(source="profile.display_name", read_only=True)
    headline = serializers.CharField(source="profile.headline", read_only=True)
    location = serializers.CharField(source="profile.location", read_only=True)
    timezone = serializers.CharField(source="profile.timezone", read_only=True)
    locale = serializers.CharField(source="profile.locale", read_only=True)
    marketing_opt_in = serializers.BooleanField(source="profile.marketing_opt_in", read_only=True)
    email_verified = serializers.BooleanField(source="is_email_verified", read_only=True)
    plan = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "date_joined",
            "email_verified",
            "admin_role",
            "plan",
            *PROFILE_FIELDS,
        ]
        read_only_fields = fields

    def get_plan(self, obj: User) -> str:
        return plan_for(obj)


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = PROFILE_FIELDS

    def validate_timezone(self, value: str) -> str:
        validate_timezone_name(value)
        return value


class AdminUserSerializer(serializers.ModelSerializer):
    email_verified = serializers.BooleanField(source="is_email_verified", read_only=True)
    plan = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "email", "date_joined", "is_active", "email_verified", "admin_role", "plan"]
        read_only_fields = fields

    def get_plan(self, obj: User) -> str:
        return plan_for(obj)


class AdminRoleSerializer(serializers.Serializer):
    admin_role = serializers.ChoiceField(choices=AdminRole.choices, allow_blank=True)

    def to_representation(self, instance: Any) -> dict[str, Any]:
        return {"admin_role": instance.admin_role}

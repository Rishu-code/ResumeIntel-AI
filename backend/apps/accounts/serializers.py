from __future__ import annotations

from typing import Any

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from apps.accounts.models import User, UserProfile
from core.validators import validate_timezone_name

PROFILE_FIELDS = ["display_name", "headline", "location", "timezone", "locale", "marketing_opt_in"]


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, min_length=10, max_length=128)
    display_name = serializers.CharField(max_length=80, required=False, allow_blank=True)

    def validate_email(self, value: str) -> str:
        value = value.lower()
        if User.objects.filter(email=value).exists():
            raise serializers.ValidationError("An account with this email already exists.")
        return value

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        candidate = User(email=attrs["email"])
        validate_password(attrs["password"], user=candidate)
        return attrs


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, max_length=128)


class AccountSerializer(serializers.ModelSerializer):
    """Read model for the signed-in user, including profile fields."""

    display_name = serializers.CharField(source="profile.display_name", read_only=True)
    headline = serializers.CharField(source="profile.headline", read_only=True)
    location = serializers.CharField(source="profile.location", read_only=True)
    timezone = serializers.CharField(source="profile.timezone", read_only=True)
    locale = serializers.CharField(source="profile.locale", read_only=True)
    marketing_opt_in = serializers.BooleanField(source="profile.marketing_opt_in", read_only=True)

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "date_joined",
            *PROFILE_FIELDS,
        ]
        read_only_fields = fields


class ProfileUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = UserProfile
        fields = PROFILE_FIELDS

    def validate_timezone(self, value: str) -> str:
        validate_timezone_name(value)
        return value

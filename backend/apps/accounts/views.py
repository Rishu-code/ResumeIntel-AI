from __future__ import annotations

from typing import Any

from django.contrib.auth import authenticate, login, logout
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.models import UserProfile
from apps.accounts.serializers import (
    AccountSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
)
from apps.accounts.services import register_user
from core.audit import record
from core.serializers import EmptyBodySerializer


def _client_ip(request: Request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return ip or None


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Sets the CSRF cookie. The SPA calls this once before its first unsafe request."""

    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []

    @extend_schema(responses={200: None}, tags=["accounts"])
    def get(self, request: Request) -> Response:
        return Response({"csrf_cookie": "set"})


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "auth"

    @extend_schema(
        request=RegisterSerializer, responses={201: AccountSerializer}, tags=["accounts"]
    )
    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = register_user(
            email=data["email"],
            password=data["password"],
            display_name=data.get("display_name", ""),
        )
        return Response(AccountSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "auth"

    @extend_schema(request=LoginSerializer, responses={200: AccountSerializer}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        # DRF views are CSRF-exempt by default, so enforce the session CSRF check explicitly.
        SessionAuthentication().enforce_csrf(request)
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        user = authenticate(request, username=email, password=serializer.validated_data["password"])
        if user is None or not user.is_active:
            record(
                "account.login_failed",
                metadata={"reason": "bad_credentials"},
                ip_address=_client_ip(request),
            )
            raise AuthenticationFailed("Invalid email or password.")
        login(request, user)
        record("account.login", actor=user, obj=user, ip_address=_client_ip(request))
        return Response(AccountSerializer(user).data)


class LogoutView(generics.GenericAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = EmptyBodySerializer

    @extend_schema(responses={204: None}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        record("account.logout", actor=request.user, obj=request.user)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class MeView(generics.RetrieveUpdateAPIView):
    """GET returns the signed-in account. PATCH updates profile fields only."""

    permission_classes = [IsAuthenticated]

    def get_object(self) -> Any:
        user = self.request.user
        UserProfile.objects.get_or_create(user=user)
        return user

    def get_serializer_class(self) -> type:
        return (
            ProfileUpdateSerializer
            if self.request.method in ("PATCH", "PUT")
            else AccountSerializer
        )

    @extend_schema(tags=["accounts"])
    def get(self, request: Request, *args: object, **kwargs: object) -> Response:
        return Response(AccountSerializer(self.get_object()).data)

    @extend_schema(
        request=ProfileUpdateSerializer, responses={200: AccountSerializer}, tags=["accounts"]
    )
    def patch(self, request: Request, *args: object, **kwargs: object) -> Response:
        user = self.get_object()
        profile, _ = UserProfile.objects.get_or_create(user=user)
        serializer = ProfileUpdateSerializer(profile, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response(AccountSerializer(user).data)

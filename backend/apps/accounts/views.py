"""Account endpoints under /api/v1/auth/ and the administrative user endpoints.

Public POST endpoints enforce the CSRF token explicitly. DRF views are CSRF-exempt by default,
and these endpoints run without session authentication, so DRF would not check it for them.
Endpoints that act for a signed-in user use SessionAuthentication, which checks CSRF itself.
"""

from __future__ import annotations

import secrets
from datetime import UTC, datetime
from typing import Any

from django.conf import settings
from django.contrib.auth import authenticate, login, logout
from django.core import signing
from django.http import HttpResponseRedirect
from django.middleware.csrf import rotate_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework import generics, status
from rest_framework.authentication import SessionAuthentication as DRFSessionAuthentication
from rest_framework.exceptions import AuthenticationFailed
from rest_framework.generics import get_object_or_404
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts import lockout, oauth_google, services
from apps.accounts.authentication import mark_session_issued, session_issued_at
from apps.accounts.data_export import export_user_data
from apps.accounts.exceptions import EmailNotVerified, LoginLocked, ProviderNotConfigured
from apps.accounts.models import User, UserProfile
from apps.accounts.permissions import IsAdministrator, IsSuperAdministrator
from apps.accounts.serializers import (
    AccountDeleteSerializer,
    AccountSerializer,
    AdminRoleSerializer,
    AdminUserSerializer,
    EmailOnlySerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    VerifyEmailSerializer,
)
from core.audit import record
from core.serializers import EmptyBodySerializer

OAUTH_STATE_COOKIE = "oauth_state"
OAUTH_STATE_SALT = "accounts.google-oauth-state.v1"
# Same answer whether or not the address has an account, so endpoints cannot be used to probe.
GENERIC_SENT = "If an account exists for this email, a message has been sent."


def _client_ip(request: Request) -> str | None:
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    ip = forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
    return ip or None


class PublicPostAPIView(APIView):
    """Unauthenticated POST endpoint that still enforces the CSRF token."""

    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "auth"

    def initial(self, request: Request, *args: Any, **kwargs: Any) -> None:
        super().initial(request, *args, **kwargs)
        if request.method == "POST":
            DRFSessionAuthentication().enforce_csrf(request)


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfView(APIView):
    """Sets the CSRF cookie. The SPA calls this before its first unsafe request."""

    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []

    @extend_schema(responses={200: None}, tags=["accounts"])
    def get(self, request: Request) -> Response:
        return Response({"csrf_cookie": "set"})


class RegisterView(PublicPostAPIView):
    @extend_schema(
        request=RegisterSerializer, responses={201: AccountSerializer}, tags=["accounts"]
    )
    def post(self, request: Request) -> Response:
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = services.register_user(
            email=data["email"],
            password=data["password"],
            display_name=data.get("display_name", ""),
        )
        # No session yet: the account must verify its email before it can log in.
        return Response(AccountSerializer(user).data, status=status.HTTP_201_CREATED)


class LoginView(PublicPostAPIView):
    @extend_schema(request=LoginSerializer, responses={200: AccountSerializer}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].lower()
        ip = _client_ip(request)

        if lockout.is_locked(email):
            record("account.login_locked", metadata={}, ip_address=ip)
            raise LoginLocked()

        user = authenticate(request, username=email, password=serializer.validated_data["password"])
        if user is None or not user.is_active:
            lockout.record_failure(email)
            record("account.login_failed", metadata={"reason": "bad_credentials"}, ip_address=ip)
            raise AuthenticationFailed("Invalid email or password.")

        if not user.is_email_verified:
            # Reached only with the correct password, so it reveals nothing to other people.
            raise EmailNotVerified()

        lockout.clear(email)
        login(request, user)  # rotates the session key
        mark_session_issued(request)
        record("account.login", actor=user, obj=user, ip_address=ip)
        return Response(AccountSerializer(user).data)


class LogoutView(generics.GenericAPIView):
    """Ends the current session. Other sessions for the account are unaffected."""

    permission_classes = [IsAuthenticated]
    serializer_class = EmptyBodySerializer

    @extend_schema(responses={204: None}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        record("account.logout", actor=request.user, obj=request.user)
        logout(request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class RefreshView(generics.GenericAPIView):
    """Rotates the session id and CSRF token. Never extends the absolute session lifetime."""

    permission_classes = [IsAuthenticated]
    serializer_class = EmptyBodySerializer

    @extend_schema(tags=["accounts"])
    def post(self, request: Request) -> Response:
        http_request = request._request
        http_request.session.cycle_key()  # the previous session id stops working
        rotate_token(http_request)
        issued_at = session_issued_at(http_request) or timezone.now().timestamp()
        return Response(
            {
                "session_rotated": True,
                "idle_timeout_seconds": settings.SESSION_COOKIE_AGE,
                "absolute_expires_at": datetime.fromtimestamp(
                    issued_at + settings.SESSION_ABSOLUTE_MAX_AGE, tz=UTC
                ),
            }
        )


class VerifyEmailView(PublicPostAPIView):
    @extend_schema(
        request=VerifyEmailSerializer, responses={200: OpenApiTypes.OBJECT}, tags=["accounts"]
    )
    def post(self, request: Request) -> Response:
        serializer = VerifyEmailSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.verify_email(token=serializer.validated_data["token"])
        return Response({"email_verified": True})


class ResendVerificationView(PublicPostAPIView):
    @extend_schema(request=EmailOnlySerializer, responses={202: None}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        serializer = EmailOnlySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.request_verification_email(email=serializer.validated_data["email"])
        return Response({"detail": GENERIC_SENT}, status=status.HTTP_202_ACCEPTED)


class PasswordResetRequestView(PublicPostAPIView):
    @extend_schema(request=EmailOnlySerializer, responses={202: None}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        serializer = EmailOnlySerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.request_password_reset(email=serializer.validated_data["email"])
        return Response({"detail": GENERIC_SENT}, status=status.HTTP_202_ACCEPTED)


class PasswordResetConfirmView(PublicPostAPIView):
    @extend_schema(
        request=PasswordResetConfirmSerializer,
        responses={200: OpenApiTypes.OBJECT},
        tags=["accounts"],
    )
    def post(self, request: Request) -> Response:
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        services.confirm_password_reset(
            uid=data["uid"], token=data["token"], password=data["password"]
        )
        return Response({"password_reset": True})


class ProfileView(generics.RetrieveUpdateAPIView):
    """GET returns the signed-in account. PATCH updates profile fields only."""

    permission_classes = [IsAuthenticated]

    def get_object(self) -> Any:
        user = self.request.user
        UserProfile.objects.get_or_create(user=user)
        return user

    def get_serializer_class(self) -> type:
        return ProfileUpdateSerializer if self.request.method == "PATCH" else AccountSerializer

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


class PasswordChangeView(generics.GenericAPIView):
    """Changes the password and revokes every other session for the account."""

    permission_classes = [IsAuthenticated]
    serializer_class = PasswordChangeSerializer

    @extend_schema(request=PasswordChangeSerializer, responses={204: None}, tags=["accounts"])
    def post(self, request: Request) -> Response:
        serializer = PasswordChangeSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.change_password(
            user=request.user,
            request=request._request,
            current_password=serializer.validated_data["current_password"],
            new_password=serializer.validated_data["new_password"],
        )
        return Response(status=status.HTTP_204_NO_CONTENT)


class AccountDeleteView(generics.GenericAPIView):
    """Deletes the signed-in account after the password is confirmed. Irreversible."""

    permission_classes = [IsAuthenticated]
    serializer_class = AccountDeleteSerializer

    @extend_schema(request=AccountDeleteSerializer, responses={204: None}, tags=["accounts"])
    def delete(self, request: Request) -> Response:
        serializer = AccountDeleteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.delete_account(user=request.user, password=serializer.validated_data["password"])
        logout(request._request)
        return Response(status=status.HTTP_204_NO_CONTENT)


class DataExportView(APIView):
    permission_classes = [IsAuthenticated]
    throttle_scope = "export"

    @extend_schema(responses={200: OpenApiTypes.OBJECT}, tags=["accounts"])
    def get(self, request: Request) -> Response:
        record("account.data_exported", actor=request.user, obj=request.user)
        return Response(export_user_data(request.user))


class AdminUserListView(generics.ListAPIView):
    """Administrators can look up accounts. Passwords and private content are never included."""

    permission_classes = [IsAdministrator]
    serializer_class = AdminUserSerializer

    def get_queryset(self) -> Any:
        queryset = User.objects.all().order_by("-date_joined")
        search = self.request.query_params.get("search", "").strip()
        if search:
            queryset = queryset.filter(email__icontains=search)
        return queryset


class AdminUserRoleView(generics.GenericAPIView):
    """Only super administrators can grant or revoke administrative roles."""

    permission_classes = [IsSuperAdministrator]
    serializer_class = AdminRoleSerializer
    queryset = User.objects.all()

    @extend_schema(
        request=AdminRoleSerializer, responses={200: AdminRoleSerializer}, tags=["accounts"]
    )
    def patch(self, request: Request, pk: str) -> Response:
        target = get_object_or_404(User.objects.all(), pk=pk)
        serializer = AdminRoleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        services.set_admin_role(
            actor=request.user, target=target, role=serializer.validated_data["admin_role"]
        )
        return Response(AdminRoleSerializer(target).data)


def _login_redirect(reason: str) -> HttpResponseRedirect:
    return HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL}/login?error={reason}")


def _read_oauth_state(value: str | None) -> str | None:
    if not value:
        return None
    try:
        return str(
            signing.loads(value, salt=OAUTH_STATE_SALT, max_age=settings.OAUTH_STATE_MAX_AGE)
        )
    except signing.BadSignature:
        return None


class GoogleStartView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "auth"

    @extend_schema(tags=["accounts"], responses={302: None, 503: None})
    def get(self, request: Request) -> HttpResponseRedirect:
        if not oauth_google.is_configured():
            raise ProviderNotConfigured()
        state = secrets.token_urlsafe(32)
        response = HttpResponseRedirect(oauth_google.build_authorize_url(state))
        response.set_cookie(
            OAUTH_STATE_COOKIE,
            signing.dumps(state, salt=OAUTH_STATE_SALT),
            max_age=settings.OAUTH_STATE_MAX_AGE,
            httponly=True,
            samesite="Lax",
            secure=settings.SESSION_COOKIE_SECURE,
        )
        return response


class GoogleCallbackView(APIView):
    permission_classes = [AllowAny]
    authentication_classes: list[Any] = []
    throttle_scope = "auth"

    @extend_schema(tags=["accounts"], responses={302: None, 503: None})
    def get(self, request: Request) -> HttpResponseRedirect:
        if not oauth_google.is_configured():
            raise ProviderNotConfigured()

        code = request.query_params.get("code", "")
        returned_state = request.query_params.get("state", "")
        expected_state = _read_oauth_state(request.COOKIES.get(OAUTH_STATE_COOKIE))
        if (
            request.query_params.get("error")
            or not code
            or not returned_state
            or not expected_state
            or not secrets.compare_digest(returned_state, expected_state)
        ):
            return _login_redirect("google_sign_in_failed")

        try:
            user = services.sign_in_with_google(
                oauth_google.fetch_userinfo(oauth_google.exchange_code(code))
            )
        except oauth_google.GoogleOAuthError:
            return _login_redirect("google_sign_in_failed")

        login(request._request, user)
        mark_session_issued(request._request)
        record(
            "account.login",
            actor=user,
            obj=user,
            metadata={"method": "google"},
            ip_address=_client_ip(request),
        )
        response = HttpResponseRedirect(f"{settings.FRONTEND_BASE_URL}/dashboard")
        response.delete_cookie(OAUTH_STATE_COOKIE)
        return response

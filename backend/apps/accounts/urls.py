from django.urls import path

from apps.accounts.views import (
    AccountDeleteView,
    AdminUserListView,
    AdminUserRoleView,
    CsrfView,
    DataExportView,
    GoogleCallbackView,
    GoogleStartView,
    LoginView,
    LogoutView,
    PasswordChangeView,
    PasswordResetConfirmView,
    PasswordResetRequestView,
    ProfileView,
    RefreshView,
    RegisterView,
    ResendVerificationView,
    VerifyEmailView,
)

urlpatterns = [
    path("auth/csrf/", CsrfView.as_view(), name="auth-csrf"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/refresh/", RefreshView.as_view(), name="auth-refresh"),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path(
        "auth/verify-email/resend/",
        ResendVerificationView.as_view(),
        name="auth-verify-email-resend",
    ),
    path("auth/password-reset/", PasswordResetRequestView.as_view(), name="auth-password-reset"),
    path(
        "auth/password-reset-confirm/",
        PasswordResetConfirmView.as_view(),
        name="auth-password-reset-confirm",
    ),
    path("auth/profile/", ProfileView.as_view(), name="auth-profile"),
    # Earlier name for the same endpoint, kept so existing clients keep working.
    path("auth/me/", ProfileView.as_view(), name="auth-me"),
    path("auth/password/change/", PasswordChangeView.as_view(), name="auth-password-change"),
    path("auth/account/", AccountDeleteView.as_view(), name="auth-account"),
    path("auth/data-export/", DataExportView.as_view(), name="auth-data-export"),
    path("auth/google/", GoogleStartView.as_view(), name="auth-google"),
    path("auth/google/callback/", GoogleCallbackView.as_view(), name="auth-google-callback"),
    path("auth/admin/users/", AdminUserListView.as_view(), name="auth-admin-users"),
    path(
        "auth/admin/users/<uuid:pk>/role/",
        AdminUserRoleView.as_view(),
        name="auth-admin-user-role",
    ),
]

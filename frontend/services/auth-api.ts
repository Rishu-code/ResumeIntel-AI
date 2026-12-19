import { apiBaseUrl, apiRequest } from "@/services/api-client";
import type { Account, SessionRefresh } from "@/types/auth";

export interface RegisterPayload {
  email: string;
  password: string;
  display_name?: string;
}

export interface ProfilePatch {
  display_name?: string;
  headline?: string;
  location?: string;
  timezone?: string;
  marketing_opt_in?: boolean;
}

/** Account endpoints. Every call goes through apiRequest, so CSRF and cookies are handled there. */
export const authApi = {
  register: (payload: RegisterPayload) =>
    apiRequest<Account>("/auth/register/", { method: "POST", body: payload }),

  login: (email: string, password: string) =>
    apiRequest<Account>("/auth/login/", { method: "POST", body: { email, password } }),

  logout: () => apiRequest<null>("/auth/logout/", { method: "POST" }),

  refresh: () => apiRequest<SessionRefresh>("/auth/refresh/", { method: "POST" }),

  profile: () => apiRequest<Account>("/auth/profile/"),

  updateProfile: (patch: ProfilePatch) =>
    apiRequest<Account>("/auth/profile/", { method: "PATCH", body: patch }),

  verifyEmail: (token: string) =>
    apiRequest<{ email_verified: boolean }>("/auth/verify-email/", {
      method: "POST",
      body: { token },
    }),

  resendVerification: (email: string) =>
    apiRequest<{ detail: string }>("/auth/verify-email/resend/", {
      method: "POST",
      body: { email },
    }),

  requestPasswordReset: (email: string) =>
    apiRequest<{ detail: string }>("/auth/password-reset/", { method: "POST", body: { email } }),

  confirmPasswordReset: (uid: string, token: string, password: string) =>
    apiRequest<{ password_reset: boolean }>("/auth/password-reset-confirm/", {
      method: "POST",
      body: { uid, token, password },
    }),

  changePassword: (currentPassword: string, newPassword: string) =>
    apiRequest<null>("/auth/password/change/", {
      method: "POST",
      body: { current_password: currentPassword, new_password: newPassword },
    }),

  deleteAccount: (password: string) =>
    apiRequest<null>("/auth/account/", { method: "DELETE", body: { password } }),
};

/** Starts Google sign-in. The backend answers 503 until Google credentials are configured. */
export function googleSignInUrl(): string {
  return `${apiBaseUrl()}/auth/google/`;
}

/** Downloads the signed-in account's data as a JSON file, without any other account's data. */
export async function downloadAccountData(): Promise<void> {
  const data = await apiRequest<unknown>("/auth/data-export/");
  const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = "resumeintel-data-export.json";
  link.click();
  URL.revokeObjectURL(url);
}

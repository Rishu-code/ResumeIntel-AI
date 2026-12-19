import { ApiError } from "@/types/api";

/** Plain-language messages for account error codes returned by the backend. */
const MESSAGES: Record<string, string> = {
  authentication_failed: "Invalid email or password.",
  email_not_verified: "Verify your email address before logging in. Check your inbox for the link.",
  login_locked: "Too many failed attempts. Wait 15 minutes, then try again.",
  invalid_token: "This link is invalid or has expired. Request a new one.",
  token_expired: "This link has expired. Request a new one.",
  wrong_password: "The current password is incorrect.",
  rate_limited: "Too many requests. Wait a moment and try again.",
  not_authenticated: "Your session has ended. Log in again.",
  permission_denied: "You do not have permission to do that.",
  provider_not_configured: "This sign-in method is not available yet.",
  network_error: "We could not reach the server. Check your connection and try again.",
};

export function authErrorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    return MESSAGES[error.code] ?? error.message;
  }
  if (error instanceof TypeError) {
    // fetch() rejects with TypeError when the network is unreachable.
    return MESSAGES.network_error ?? "Something went wrong. Try again.";
  }
  return "Something went wrong. Try again.";
}

/** Field-level validation messages from the backend, keyed by field name. */
export function fieldErrors(error: unknown): Record<string, string> {
  if (!(error instanceof ApiError) || !error.details) return {};
  const result: Record<string, string> = {};
  for (const [field, value] of Object.entries(error.details)) {
    if (Array.isArray(value) && typeof value[0] === "string") result[field] = value[0];
  }
  return result;
}

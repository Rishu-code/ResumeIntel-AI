/** Plan from subscriptions. "guest" is anonymous and never appears on an account. */
export type Plan = "guest" | "free" | "pro" | "premium";

/** Administrative role. Separate from the plan: it grants admin actions, never plan features. */
export type AdminRole = "" | "administrator" | "super_administrator";

/** The signed-in account as returned by GET /api/v1/auth/profile/. */
export interface Account {
  id: string;
  email: string;
  date_joined: string;
  email_verified: boolean;
  admin_role: AdminRole;
  plan: Plan;
  display_name: string;
  headline: string;
  location: string;
  timezone: string;
  locale: string;
  marketing_opt_in: boolean;
}

export interface SessionRefresh {
  session_rotated: boolean;
  idle_timeout_seconds: number;
  absolute_expires_at: string;
}

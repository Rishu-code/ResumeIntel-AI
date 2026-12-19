import { cookies } from "next/headers";

import { apiBaseUrl } from "@/services/api-client";
import type { Account } from "@/types/auth";

/**
 * Asks the backend who the request's session belongs to. Runs on the server, forwarding the
 * browser's cookies, so a forged or expired session cookie is rejected by the API itself.
 * Returns null when the session is missing, invalid or expired.
 */
export async function getServerAccount(): Promise<Account | null> {
  const cookieStore = await cookies();
  if (!cookieStore.has("sessionid")) return null;

  const response = await fetch(`${apiBaseUrl()}/auth/profile/`, {
    headers: { Accept: "application/json", cookie: cookieStore.toString() },
    cache: "no-store",
  });
  if (!response.ok) return null;

  const payload = (await response.json()) as { data?: Account };
  return payload.data ?? null;
}

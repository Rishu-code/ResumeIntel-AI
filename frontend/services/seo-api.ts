import { apiBaseUrl } from "@/services/api-client";
import type { RolePage } from "@/types/seo";

const REVALIDATE_SECONDS = 3600;

/**
 * Loads one published role page on the server. Returns null when the page does not exist or is
 * still a draft (the API answers 404 for both), so the caller can show a not-found page.
 */
export async function getRolePage(slug: string): Promise<RolePage | null> {
  const response = await fetch(`${apiBaseUrl()}/seo/role-pages/${encodeURIComponent(slug)}/`, {
    headers: { Accept: "application/json" },
    next: { revalidate: REVALIDATE_SECONDS },
  });
  if (response.status === 404) return null;
  if (!response.ok) {
    throw new Error(`Role page request failed with status ${response.status}`);
  }
  const body = (await response.json()) as { data: RolePage };
  return body.data;
}

/** Serialises JSON-LD for a script tag. Escaping "<" stops stored text closing the tag. */
export function jsonLdScript(value: unknown): string {
  return JSON.stringify(value).replace(/</g, "\\u003c");
}

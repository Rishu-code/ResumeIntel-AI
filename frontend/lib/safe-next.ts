/**
 * Returns `next` only when it is a path on this site. Anything else (absolute URLs, protocol-relative
 * `//host` paths, backslash tricks) falls back to the dashboard, so login cannot redirect offsite.
 */
export function safeNextPath(next: string | null | undefined, fallback = "/dashboard"): string {
  if (!next || !next.startsWith("/") || next.startsWith("//") || next.includes("\\")) {
    return fallback;
  }
  try {
    const url = new URL(next, "http://local.invalid");
    if (url.origin !== "http://local.invalid") return fallback;
  } catch {
    return fallback;
  }
  return next;
}

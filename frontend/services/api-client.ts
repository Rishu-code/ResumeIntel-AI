import { env } from "@/lib/env";
import { ApiError, type ApiErrorBody } from "@/types/api";

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Override the request id header (defaults to a random UUID). */
  requestId?: string;
}

const UNSAFE_METHODS = new Set(["POST", "PUT", "PATCH", "DELETE"]);
export const CSRF_COOKIE = "csrftoken";
export const CSRF_HEADER = "X-CSRFToken";

/** Base URL for the versioned API, e.g. http://localhost:8000/api/v1 */
export function apiBaseUrl(): string {
  const root = env.NEXT_PUBLIC_API_BASE_URL.replace(/\/+$/, "");
  return `${root}/api/${env.NEXT_PUBLIC_API_VERSION}`;
}

/** Reads one cookie from `document.cookie`. Returns null on the server or when absent. */
export function readCookie(
  name: string,
  source: string | undefined = currentCookieString(),
): string | null {
  if (!source) return null;
  for (const part of source.split(";")) {
    const [key, ...rest] = part.trim().split("=");
    if (key === name) return decodeURIComponent(rest.join("="));
  }
  return null;
}

function currentCookieString(): string | undefined {
  return typeof document === "undefined" ? undefined : document.cookie;
}

function isApiErrorBody(value: unknown): value is ApiErrorBody {
  return (
    typeof value === "object" &&
    value !== null &&
    "error" in value &&
    typeof (value as { error: unknown }).error === "object"
  );
}

/**
 * Makes sure the browser holds a CSRF token before an unsafe request. The token is read from the
 * csrftoken cookie that GET /auth/csrf/ sets. Login rotates it, so it is read again each time.
 */
export async function csrfToken(): Promise<string | null> {
  const existing = readCookie(CSRF_COOKIE);
  if (existing) return existing;
  await fetch(`${apiBaseUrl()}/auth/csrf/`, {
    credentials: "include",
    headers: { Accept: "application/json" },
  });
  return readCookie(CSRF_COOKIE);
}

/**
 * Thin fetch wrapper: adds the version prefix, JSON handling, a request id header, the CSRF
 * header for unsafe methods, and converts error envelopes into ApiError.
 * Cookies (session and CSRF) travel with every request via `credentials: "include"`.
 */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, requestId, headers, method, ...init } = options;
  const verb = (method ?? "GET").toUpperCase();
  const finalHeaders = new Headers(headers);
  finalHeaders.set("Accept", "application/json");
  finalHeaders.set("X-Request-ID", requestId ?? crypto.randomUUID());
  if (body !== undefined) {
    finalHeaders.set("Content-Type", "application/json");
  }
  if (UNSAFE_METHODS.has(verb) && typeof window !== "undefined") {
    const token = await csrfToken();
    if (token) finalHeaders.set(CSRF_HEADER, token);
  }

  const response = await fetch(`${apiBaseUrl()}${path}`, {
    ...init,
    method: verb,
    headers: finalHeaders,
    body: body === undefined ? undefined : JSON.stringify(body),
    credentials: "include",
  });

  const text = await response.text();
  const payload: unknown = text ? safeJsonParse(text) : null;

  if (!response.ok) {
    if (isApiErrorBody(payload)) {
      throw new ApiError(response.status, payload.error);
    }
    throw new ApiError(response.status, {
      code: "http_error",
      message: `Request failed with status ${response.status}`,
      details: null,
      request_id: response.headers.get("X-Request-ID"),
    });
  }

  return unwrapEnvelope<T>(payload);
}

/**
 * Downloads a file from the API into the browser. Errors use the same envelope as apiRequest and
 * are thrown as ApiError, so the caller shows the same message.
 */
export async function apiDownload(path: string, fallbackName: string): Promise<void> {
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    method: "GET",
    headers: { "X-Request-ID": crypto.randomUUID() },
    credentials: "include",
  });
  if (!response.ok) {
    const text = await response.text();
    const payload: unknown = text ? safeJsonParse(text) : null;
    if (isApiErrorBody(payload)) {
      throw new ApiError(response.status, payload.error);
    }
    throw new ApiError(response.status, {
      code: "http_error",
      message: `Request failed with status ${response.status}`,
      details: null,
      request_id: response.headers.get("X-Request-ID"),
    });
  }
  const blob = await response.blob();
  const name = fileNameFrom(response.headers.get("Content-Disposition")) ?? fallbackName;
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function fileNameFrom(header: string | null): string | null {
  return header?.match(/filename="([^"]+)"/)?.[1] ?? null;
}

/**
 * The backend wraps every success body as {data, meta}. Callers get the inner data. Payloads
 * without that shape (for example test doubles or plain files) are returned unchanged.
 */
export function unwrapEnvelope<T>(payload: unknown): T {
  if (typeof payload === "object" && payload !== null && "data" in payload && "meta" in payload) {
    return (payload as { data: T }).data;
  }
  return payload as T;
}

function safeJsonParse(text: string): unknown {
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

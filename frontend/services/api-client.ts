import { env } from "@/lib/env";
import { ApiError, type ApiErrorBody } from "@/types/api";

export interface RequestOptions extends Omit<RequestInit, "body"> {
  body?: unknown;
  /** Override the request id header (defaults to a random UUID). */
  requestId?: string;
}

/** Base URL for the versioned API, e.g. http://localhost:8000/api/v1 */
export function apiBaseUrl(): string {
  const root = env.NEXT_PUBLIC_API_BASE_URL.replace(/\/+$/, "");
  return `${root}/api/${env.NEXT_PUBLIC_API_VERSION}`;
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
 * Thin fetch wrapper: adds the version prefix, JSON handling, a request id
 * header for tracing, and converts error envelopes into ApiError.
 */
export async function apiRequest<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { body, requestId, headers, ...init } = options;
  const finalHeaders = new Headers(headers);
  finalHeaders.set("Accept", "application/json");
  finalHeaders.set("X-Request-ID", requestId ?? crypto.randomUUID());
  if (body !== undefined) {
    finalHeaders.set("Content-Type", "application/json");
  }

  const response = await fetch(`${apiBaseUrl()}${path}`, {
    ...init,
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

  return payload as T;
}

function safeJsonParse(text: string): unknown {
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

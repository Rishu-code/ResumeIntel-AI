import { afterEach, describe, expect, it, vi } from "vitest";

import { apiBaseUrl, apiRequest } from "@/services/api-client";
import { ApiError } from "@/types/api";

afterEach(() => {
  vi.restoreAllMocks();
});

describe("apiBaseUrl", () => {
  it("adds the versioned prefix", () => {
    expect(apiBaseUrl()).toBe("http://localhost:8000/api/v1");
  });
});

describe("apiRequest", () => {
  it("returns parsed JSON on success", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ status: "ok" }), { status: 200 })),
    );
    await expect(apiRequest<{ status: string }>("/health/live/")).resolves.toEqual({
      status: "ok",
    });
  });

  it("converts the backend error envelope into ApiError", async () => {
    const body = {
      error: {
        code: "not_found",
        message: "Not found.",
        details: null,
        request_id: "req-123",
      },
    };
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify(body), { status: 404 })),
    );

    const error = await apiRequest("/missing/").catch((e: unknown) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).status).toBe(404);
    expect((error as ApiError).code).toBe("not_found");
    expect((error as ApiError).requestId).toBe("req-123");
  });

  it("falls back to a generic ApiError when the body is not an envelope", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("<html>", { status: 502 })),
    );
    const error = await apiRequest("/down/").catch((e: unknown) => e);
    expect((error as ApiError).code).toBe("http_error");
    expect((error as ApiError).status).toBe(502);
  });
});

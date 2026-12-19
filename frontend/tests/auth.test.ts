import { afterEach, describe, expect, it, vi } from "vitest";

import { authErrorMessage, fieldErrors } from "@/lib/auth-messages";
import { safeNextPath } from "@/lib/safe-next";
import { apiRequest, readCookie } from "@/services/api-client";
import { ApiError } from "@/types/api";

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
  document.cookie = "csrftoken=; Max-Age=0; path=/";
});

describe("safeNextPath", () => {
  it("keeps a path on this site", () => {
    expect(safeNextPath("/dashboard/account")).toBe("/dashboard/account");
    expect(safeNextPath("/dashboard?tab=2")).toBe("/dashboard?tab=2");
  });

  it("falls back to the dashboard for anything that leaves the site", () => {
    for (const bad of [
      "https://evil.example",
      "//evil.example",
      "/\\evil.example",
      "dashboard",
      "",
      null,
      undefined,
    ]) {
      expect(safeNextPath(bad)).toBe("/dashboard");
    }
  });

  it("respects a custom fallback", () => {
    expect(safeNextPath("https://evil.example", "/")).toBe("/");
  });
});

describe("authErrorMessage", () => {
  it("gives a plain-language message for known account codes", () => {
    const error = new ApiError(403, {
      code: "email_not_verified",
      message: "raw backend text",
      details: null,
      request_id: null,
    });
    expect(authErrorMessage(error)).toContain("Verify your email");
  });

  it("uses the backend message for codes it does not know", () => {
    const error = new ApiError(400, {
      code: "something_new",
      message: "Specific text",
      details: null,
      request_id: null,
    });
    expect(authErrorMessage(error)).toBe("Specific text");
  });

  it("explains network failures", () => {
    expect(authErrorMessage(new TypeError("Failed to fetch"))).toContain(
      "could not reach the server",
    );
  });
});

describe("fieldErrors", () => {
  it("maps the first message of each field", () => {
    const error = new ApiError(400, {
      code: "validation_error",
      message: "Invalid",
      details: { email: ["Already exists."], password: ["Too short.", "Too common."] },
      request_id: null,
    });
    expect(fieldErrors(error)).toEqual({ email: "Already exists.", password: "Too short." });
  });
});

describe("readCookie", () => {
  it("reads a named cookie from a cookie string", () => {
    expect(readCookie("csrftoken", "a=1; csrftoken=abc123; b=2")).toBe("abc123");
    expect(readCookie("missing", "a=1")).toBeNull();
    expect(readCookie("csrftoken", undefined)).toBeNull();
  });
});

describe("apiRequest CSRF handling", () => {
  it("sends the CSRF token from the cookie on unsafe requests", async () => {
    document.cookie = "csrftoken=token-from-cookie; path=/";
    const fetchMock = vi.fn(
      async (_url: string, _init?: RequestInit) => new Response(null, { status: 204 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiRequest("/auth/logout/", { method: "POST" });

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    const headers = new Headers(init.headers);
    expect(headers.get("X-CSRFToken")).toBe("token-from-cookie");
    expect(init.credentials).toBe("include");
  });

  it("fetches the CSRF cookie first when none is present", async () => {
    const calls: string[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (url: string) => {
        calls.push(url);
        if (url.endsWith("/auth/csrf/")) {
          document.cookie = "csrftoken=fresh-token; path=/";
          return new Response(null, { status: 200 });
        }
        return new Response(JSON.stringify({ data: { ok: true } }), { status: 200 });
      }),
    );

    await apiRequest("/auth/login/", {
      method: "POST",
      body: { email: "a@example.test", password: "x" },
    });

    expect(calls[0]).toMatch(/\/auth\/csrf\/$/);
    expect(calls[1]).toMatch(/\/auth\/login\/$/);
  });

  it("does not send a CSRF header on reads", async () => {
    document.cookie = "csrftoken=token-from-cookie; path=/";
    const fetchMock = vi.fn(
      async (_url: string, _init?: RequestInit) =>
        new Response(JSON.stringify({ data: {} }), { status: 200 }),
    );
    vi.stubGlobal("fetch", fetchMock);

    await apiRequest("/auth/profile/");

    const init = fetchMock.mock.calls[0]?.[1] as RequestInit;
    expect(new Headers(init.headers).get("X-CSRFToken")).toBeNull();
  });
});

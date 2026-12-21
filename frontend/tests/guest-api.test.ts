import { afterEach, describe, expect, it, vi } from "vitest";

import { submitFirstScore } from "@/services/guest-api";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("submitFirstScore", () => {
  it("posts the text as JSON to the guest endpoint and returns the analysis", async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
        const url = String(input);
        calls.push({ url, init });
        if (url.includes("/auth/csrf/")) return new Response("", { status: 200 });
        return new Response(
          JSON.stringify({
            data: { id: "x", status: "completed", result: { overall: 60 } },
            meta: { request_id: "r" },
          }),
          { status: 201 },
        );
      }),
    );

    const analysis = await submitFirstScore("Jane Example");

    expect(analysis.status).toBe("completed");
    const post = calls.find((call) => call.url.endsWith("/guest/analyses/"));
    expect(post?.init?.method).toBe("POST");
    expect(post?.init?.credentials).toBe("include");
    expect(JSON.parse(String(post?.init?.body))).toEqual({ resume_text: "Jane Example" });
  });
});

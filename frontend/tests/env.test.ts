import { describe, expect, it } from "vitest";

import { parsePublicEnv } from "@/lib/env";

describe("parsePublicEnv", () => {
  it("accepts a valid configuration and applies defaults", () => {
    const parsed = parsePublicEnv({
      NEXT_PUBLIC_API_BASE_URL: "http://localhost:8000",
    });
    expect(parsed.NEXT_PUBLIC_APP_NAME).toBe("ResumeIntel AI");
    expect(parsed.NEXT_PUBLIC_API_VERSION).toBe("v1");
  });

  it("rejects a missing or malformed API base URL with a readable message", () => {
    expect(() => parsePublicEnv({ NEXT_PUBLIC_API_BASE_URL: "not a url" })).toThrow(
      /NEXT_PUBLIC_API_BASE_URL must be a valid URL/,
    );
  });

  it("rejects an unsupported API version", () => {
    expect(() =>
      parsePublicEnv({
        NEXT_PUBLIC_API_BASE_URL: "http://localhost:8000",
        NEXT_PUBLIC_API_VERSION: "v9",
      }),
    ).toThrow(/Invalid frontend environment/);
  });
});

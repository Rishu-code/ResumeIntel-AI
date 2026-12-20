import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { RolePageView } from "@/components/marketing/role-page-view";
import { getRolePage, jsonLdScript } from "@/services/seo-api";
import type { RolePage } from "@/types/seo";

const PAGE: RolePage = {
  id: "1",
  slug: "software-engineer",
  path: "/resume-checker/software-engineer",
  role_name: "Software engineer",
  title: "Software engineer resume checker",
  h1: "Software engineer resume checker",
  meta_description: "Check a software engineer resume for structure and evidence gaps.",
  intro: "A short introduction to the checker.",
  faq: [
    { question: "Is the first check free?", answer: "Yes. No sign-up is needed." },
    { question: "What does it look at?", answer: "Sections, keywords and bullets." },
  ],
  structured_data: [
    {
      "@context": "https://schema.org",
      "@type": "FAQPage",
      mainEntity: [
        {
          "@type": "Question",
          name: "Is the first check free?",
          acceptedAnswer: { "@type": "Answer", text: "Yes. No sign-up is needed." },
        },
      ],
    },
  ],
  published_at: "2026-12-20T00:00:00Z",
};

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("role checker page view", () => {
  it("shows the H1, the intro and every FAQ entry", () => {
    render(<RolePageView page={PAGE} />);
    expect(screen.getByRole("heading", { level: 1, name: PAGE.h1 })).toBeInTheDocument();
    expect(screen.getByText(PAGE.intro)).toBeInTheDocument();
    expect(screen.getByText("Is the first check free?")).toBeInTheDocument();
    expect(screen.getByText("Sections, keywords and bullets.")).toBeInTheDocument();
  });

  it("renders the server-built JSON-LD into a ld+json script", () => {
    const { container } = render(<RolePageView page={PAGE} />);
    const script = container.querySelector('script[type="application/ld+json"]');
    expect(script).not.toBeNull();
    expect(JSON.parse(script?.textContent ?? "{}")["@type"]).toBe("FAQPage");
  });

  it("escapes angle brackets in JSON-LD so stored text cannot close the tag", () => {
    const value = { name: "</script><script>alert(1)</script>" };
    const escaped = jsonLdScript(value);
    expect(escaped).not.toContain("<");
    expect(JSON.parse(escaped)).toEqual(value);
  });
});

describe("getRolePage", () => {
  it("returns the data of a published page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response(JSON.stringify({ data: PAGE }), { status: 200 })),
    );
    await expect(getRolePage("software-engineer")).resolves.toEqual(PAGE);
  });

  it("returns null for a missing or draft page (the API answers 404 for both)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("{}", { status: 404 })),
    );
    await expect(getRolePage("draft-role")).resolves.toBeNull();
  });

  it("throws on other failures so the error page shows instead of a blank page", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => new Response("{}", { status: 500 })),
    );
    await expect(getRolePage("software-engineer")).rejects.toThrow("status 500");
  });

  it("encodes the slug in the request path", async () => {
    const fetchMock = vi.fn(
      async (_input: RequestInfo | URL) => new Response("{}", { status: 404 }),
    );
    vi.stubGlobal("fetch", fetchMock);
    await getRolePage("a/b");
    expect(String(fetchMock.mock.calls[0]?.[0])).toContain("/seo/role-pages/a%2Fb/");
  });
});

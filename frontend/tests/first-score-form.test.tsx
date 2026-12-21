import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { FirstScoreForm } from "@/components/marketing/first-score-form";
import type { GuestAnalysis } from "@/services/guest-api";
import { ApiError } from "@/types/api";

const mocks = vi.hoisted(() => ({ submit: vi.fn() }));

vi.mock("@/services/guest-api", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/services/guest-api")>();
  return { ...actual, submitFirstScore: mocks.submit };
});

const COMPLETED: GuestAnalysis = {
  id: "11111111-1111-4111-8111-111111111111",
  status: "completed",
  created_at: "2026-12-20T00:00:00Z",
  expires_at: "2026-12-21T00:00:00Z",
  result: {
    version: "1.0.0",
    overall: 72,
    confidence: 80,
    issue_count: 5,
    top_issues: [
      { category: "keywords", severity: "high", message: "Few job keywords are named." },
      { category: "formatting", severity: "medium", message: "Bullets are not consistent." },
    ],
    locked: ["Full list of issues with the lines they refer to", "Rewrite suggestions"],
    disclaimer: "This is a first estimate from fixed checks.",
  },
};

function typeResume(text: string) {
  fireEvent.change(screen.getByLabelText(/paste your resume text/i), { target: { value: text } });
}

beforeEach(() => {
  mocks.submit.mockReset();
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("first score form", () => {
  it("stays disabled until some resume text is pasted", () => {
    render(<FirstScoreForm />);
    const button = screen.getByRole("button", { name: /get my first score/i });
    expect(button).toBeDisabled();
    typeResume("   ");
    expect(button).toBeDisabled();
    typeResume("Jane Example\n- Built APIs");
    expect(button).toBeEnabled();
  });

  it("shows the estimate, the two top issues and what needs an account", async () => {
    mocks.submit.mockResolvedValueOnce(COMPLETED);
    render(<FirstScoreForm />);
    typeResume("  Jane Example\n- Built APIs  ");
    fireEvent.click(screen.getByRole("button", { name: /get my first score/i }));

    expect(await screen.findByText("72")).toBeInTheDocument();
    expect(mocks.submit).toHaveBeenCalledWith("Jane Example\n- Built APIs");
    expect(screen.getByText(/Coverage: 80%/)).toBeInTheDocument();
    expect(screen.getByText("Few job keywords are named.")).toBeInTheDocument();
    expect(screen.getByText("Rewrite suggestions")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /create a free account/i })).toHaveAttribute(
      "href",
      "/register",
    );
  });

  it("explains the daily limit and links to sign-up on a 429 response", async () => {
    mocks.submit.mockRejectedValueOnce(
      new ApiError(429, {
        code: "throttled",
        message: "Slow down",
        details: null,
        request_id: null,
      }),
    );
    render(<FirstScoreForm />);
    typeResume("Jane Example");
    fireEvent.click(screen.getByRole("button", { name: /get my first score/i }));
    expect(await screen.findByText(/today's limit for first checks/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /create an account/i })).toBeInTheDocument();
  });

  it("shows the server message for other API errors", async () => {
    mocks.submit.mockRejectedValueOnce(
      new ApiError(500, {
        code: "server_error",
        message: "Scoring is unavailable.",
        details: null,
        request_id: null,
      }),
    );
    render(<FirstScoreForm />);
    typeResume("Jane Example");
    fireEvent.click(screen.getByRole("button", { name: /get my first score/i }));
    expect(await screen.findByText("Scoring is unavailable.")).toBeInTheDocument();
  });

  it("reports a failed analysis instead of showing an empty result", async () => {
    mocks.submit.mockResolvedValueOnce({
      ...COMPLETED,
      status: "failed",
      result: { error: "ValueError" },
    });
    render(<FirstScoreForm />);
    typeResume("Jane Example");
    fireEvent.click(screen.getByRole("button", { name: /get my first score/i }));
    await waitFor(() => expect(screen.getByText(/could not score this text/i)).toBeInTheDocument());
    expect(screen.queryByText(/out of 100/)).not.toBeInTheDocument();
  });

  it("refuses text over the limit without sending it", () => {
    render(<FirstScoreForm />);
    typeResume("x".repeat(20001));
    expect(screen.getByText(/too long/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /get my first score/i })).toBeDisabled();
    expect(mocks.submit).not.toHaveBeenCalled();
  });
});

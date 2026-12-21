import { render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ScoreTrendPanel } from "@/features/analysis/score-trend-panel";

const mocks = vi.hoisted(() => ({ trend: vi.fn() }));

vi.mock("@/services/trend-api", () => ({ trendApi: { trend: mocks.trend } }));

const DISCLAIMER = "Scores are estimates produced by ResumeIntel AI from fixed rules.";

function point(number: number, overall: number | null) {
  return {
    version_id: `v${number}`,
    version_number: number,
    created_at: "2026-12-20T10:00:00Z",
    source: "pasted_text",
    analysis_id: overall === null ? null : `a${number}`,
    overall,
    confidence: overall === null ? null : 80,
    formula_version: overall === null ? "" : "v1",
  };
}

describe("ScoreTrendPanel", () => {
  beforeEach(() => {
    mocks.trend.mockReset();
  });

  it("shows each version's overall score and marks unanalysed versions", async () => {
    mocks.trend.mockResolvedValue({
      resume_id: "r1",
      limit: 10,
      points: [point(1, 62), point(2, null), point(3, 74)],
      disclaimer: DISCLAIMER,
    });
    render(<ScoreTrendPanel resumeId="r1" />);
    expect(await screen.findByText("Version 1")).toBeInTheDocument();
    expect(screen.getByText("62")).toBeInTheDocument();
    expect(screen.getByText("74")).toBeInTheDocument();
    expect(screen.getByText("Not analysed")).toBeInTheDocument();
    expect(screen.getByText(DISCLAIMER)).toBeInTheDocument();
  });

  it("shows an empty state when the resume has no versions", async () => {
    mocks.trend.mockResolvedValue({
      resume_id: "r1",
      limit: 10,
      points: [],
      disclaimer: DISCLAIMER,
    });
    render(<ScoreTrendPanel resumeId="r1" />);
    expect(await screen.findByText("No versions yet")).toBeInTheDocument();
  });

  it("reports a failed load", async () => {
    mocks.trend.mockRejectedValue(new Error("network down"));
    render(<ScoreTrendPanel resumeId="r1" />);
    await waitFor(() => expect(screen.getByText("network down")).toBeInTheDocument());
  });
});

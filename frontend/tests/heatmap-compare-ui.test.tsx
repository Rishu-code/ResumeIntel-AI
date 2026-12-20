import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ResumeHeatmap } from "@/features/analysis/resume-heatmap";
import { VersionCompare } from "@/features/analysis/version-compare";
import type { CompareResponse, HeatmapResponse } from "@/types/analysis";

const mocks = vi.hoisted(() => ({
  heatmap: vi.fn(),
  compare: vi.fn(),
  versions: vi.fn(),
}));

vi.mock("@/services/analysis-api", () => ({
  analysisApi: { heatmap: mocks.heatmap, compare: mocks.compare },
}));
vi.mock("@/services/resumes-api", () => ({
  resumesApi: { versions: mocks.versions },
}));

const RESUME_ID = "11111111-2222-4333-8444-555555555555";
const V1 = "aaaaaaaa-0000-4000-8000-000000000001";
const V2 = "aaaaaaaa-0000-4000-8000-000000000002";

const heatmap: HeatmapResponse = {
  version_id: V2,
  analysis_id: "an1",
  analysis_required: false,
  lines: [
    { line: 1, text: "EXPERIENCE", status: "neutral", issue_ids: [] },
    {
      line: 2,
      text: "- Responsible for tasks",
      status: "needs_improvement",
      issue_ids: ["ISS-002"],
    },
    { line: 3, text: "- Built APIs serving 2M requests", status: "strong", issue_ids: [] },
  ],
  counts: { high_priority: 0, needs_improvement: 1, optimization: 0, strong: 1, neutral: 1 },
  legend: {
    high_priority: "Red: critical or high-priority issue",
    needs_improvement: "Yellow: medium-priority issue",
    optimization: "Blue: low-priority optimisation opportunity",
    strong: "Green: numbered action bullet with no open issue",
    neutral: "No highlight",
  },
  issues: {
    "ISS-002": {
      severity: "medium",
      category: "experience",
      message: "Vague phrase: 'Responsible for'",
      explanation: "Vague wording does not say what was done.",
      suggestion: "Name the specific task.",
      source_text: "Responsible for tasks",
      score_impact: "2.00",
    },
  },
  coordinates_available: false,
};

beforeEach(() => {
  vi.clearAllMocks();
  mocks.versions.mockResolvedValue([
    {
      id: V1,
      version_number: 1,
      source: "pasted_text",
      content_sha256: "x",
      created_at: "",
      parse_confidence: null,
    },
    {
      id: V2,
      version_number: 2,
      source: "pasted_text",
      content_sha256: "y",
      created_at: "",
      parse_confidence: null,
    },
  ]);
});

describe("ResumeHeatmap", () => {
  it("shows each highlighted line with its status as text", async () => {
    mocks.heatmap.mockResolvedValueOnce(heatmap);
    render(<ResumeHeatmap resumeId={RESUME_ID} />);
    expect(await screen.findByRole("button", { name: /Responsible for tasks/ })).toBeTruthy();
    expect(screen.getByText("Needs improvement")).toBeTruthy();
    expect(screen.getByText("Strong")).toBeTruthy();
    expect(screen.getByText(/Red: critical or high-priority issue/)).toBeTruthy();
  });

  it("opens details for a highlighted line and states that no rewrite is generated", async () => {
    mocks.heatmap.mockResolvedValueOnce(heatmap);
    render(<ResumeHeatmap resumeId={RESUME_ID} />);
    fireEvent.click(await screen.findByRole("button", { name: /Responsible for tasks/ }));
    const details = screen.getByRole("region", { name: "Line details" });
    expect(details.textContent).toContain("Vague phrase: 'Responsible for'");
    expect(details.textContent).toContain("Severity: Medium priority");
    expect(details.textContent).toContain("No rewrite is generated automatically");
    expect(details.textContent).toContain("−2.00 points");
  });

  it("filters to highlighted lines only", async () => {
    mocks.heatmap.mockResolvedValueOnce(heatmap);
    render(<ResumeHeatmap resumeId={RESUME_ID} />);
    await screen.findByRole("button", { name: /Responsible for tasks/ });
    fireEvent.click(screen.getByLabelText("Show highlighted lines only"));
    expect(screen.queryByText("EXPERIENCE")).toBeNull();
    expect(screen.getByText("Responsible for tasks", { exact: false })).toBeTruthy();
  });

  it("asks for an analysis when none exists", async () => {
    mocks.heatmap.mockResolvedValueOnce({
      ...heatmap,
      analysis_required: true,
      analysis_id: null,
      lines: [],
      issues: {},
    });
    render(<ResumeHeatmap resumeId={RESUME_ID} />);
    expect(await screen.findByText("No highlights yet")).toBeTruthy();
  });
});

describe("VersionCompare", () => {
  const compare: CompareResponse = {
    from_version: V1,
    to_version: V2,
    from_number: 1,
    to_number: 2,
    operations: [
      { type: "unchanged", before: ["EXPERIENCE"], after: ["EXPERIENCE"] },
      { type: "modified", before: ["- Responsible for tasks"], after: ["- Led task delivery"] },
      { type: "added", before: [], after: ["- Built APIs"] },
    ],
    counts: { added: 1, removed: 0, modified: 1, unchanged: 1 },
    scores: {
      from: { analysis_id: "a1", overall: 48, confidence: 90 },
      to: null,
    },
  };

  it("shows changes side by side with text labels and the scores that exist", async () => {
    mocks.compare.mockResolvedValueOnce(compare);
    render(<VersionCompare resumeId={RESUME_ID} />);
    const table = await screen.findByRole("table", { name: "Side by side comparison" });
    expect(table.textContent).toContain("Changed: - Responsible for tasks");
    expect(table.textContent).toContain("Changed: - Led task delivery");
    expect(table.textContent).toContain("Added: - Built APIs");
    expect(screen.getByText("Changed lines: 1")).toBeTruthy();
    expect(screen.getByText("48 / 100")).toBeTruthy();
    expect(screen.getByText("not analysed")).toBeTruthy();
  });

  it("explains when fewer than two versions exist", async () => {
    mocks.versions.mockResolvedValueOnce([
      {
        id: V1,
        version_number: 1,
        source: "pasted_text",
        content_sha256: "x",
        created_at: "",
        parse_confidence: null,
      },
    ]);
    render(<VersionCompare resumeId={RESUME_ID} />);
    expect(await screen.findByText("Nothing to compare yet")).toBeTruthy();
  });
});

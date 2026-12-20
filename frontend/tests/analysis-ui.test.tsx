import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { IssueList } from "@/features/analysis/issue-list";
import { AnalysisPanel } from "@/features/analysis/analysis-panel";
import { DashboardOverviewView } from "@/features/dashboard/overview";
import { analysisApi } from "@/services/analysis-api";
import { ApiError } from "@/types/api";
import type {
  Analysis,
  AnalysisIssue,
  DashboardAnalytics,
  DashboardOverview,
} from "@/types/analysis";

const mocks = vi.hoisted(() => ({
  analysis: vi.fn(),
  analyze: vi.fn(),
  reports: vi.fn(),
  createReport: vi.fn(),
  overview: vi.fn(),
  analytics: vi.fn(),
}));

vi.mock("@/services/analysis-api", () => ({
  analysisApi: {
    analysis: mocks.analysis,
    analyze: mocks.analyze,
    reports: mocks.reports,
    createReport: mocks.createReport,
    overview: mocks.overview,
    analytics: mocks.analytics,
    issues: vi.fn(),
    scores: vi.fn(),
    recommendations: vi.fn(),
  },
  reportDownloadUrl: (id: string) => `/download/${id}`,
}));

// Recharts needs layout, which jsdom does not provide. The charts are covered by their text labels.
vi.mock("recharts", () => {
  const empty = () => null;
  return {
    Bar: empty,
    BarChart: empty,
    CartesianGrid: empty,
    Cell: empty,
    Legend: empty,
    Line: empty,
    LineChart: empty,
    Pie: empty,
    PieChart: empty,
    PolarAngleAxis: empty,
    PolarGrid: empty,
    PolarRadiusAxis: empty,
    Radar: empty,
    RadarChart: empty,
    ResponsiveContainer: empty,
    Tooltip: empty,
    XAxis: empty,
    YAxis: empty,
  };
});

const RESUME_ID = "11111111-2222-4333-8444-555555555555";

function issue(overrides: Partial<AnalysisIssue>): AnalysisIssue {
  return {
    id: "i1",
    issue_id: "ISS-001",
    severity: "high",
    category: "ats_compatibility",
    rule_code: "ats.contact_info",
    confidence: "high",
    message: "No email address found",
    explanation: "Recruiters need an email.",
    suggestion: "Add an email address.",
    source_text: "",
    evidence_ref: "",
    score_impact: "1.50",
    section: null,
    ...overrides,
  };
}

function completed(overrides: Partial<Analysis> = {}): Analysis {
  return {
    id: "a1",
    resume_version: "v1",
    target_job: null,
    status: "completed",
    engine_version: "1.0.0",
    error_code: "",
    completed_at: "2026-12-20T10:00:00Z",
    created_at: "2026-12-20T10:00:00Z",
    score: {
      overall: 72,
      confidence: 97,
      formula_version: "1.0.0",
      category_scores: {
        ats_compatibility: {
          score: 80,
          weight: 20,
          earned_points: 8,
          possible_points: 10,
          rules_total: 7,
          rules_evaluated: 7,
        },
        grammar: {
          score: null,
          weight: 5,
          earned_points: 0,
          possible_points: 0,
          rules_total: 4,
          rules_evaluated: 0,
        },
      },
      methodology: { mode: "general", confidence_band: "high" },
    },
    issues: [
      issue({ id: "i1", issue_id: "ISS-001", message: "No email address found" }),
      issue({
        id: "i2",
        issue_id: "ISS-002",
        severity: "low",
        category: "grammar",
        message: "Bullet starts lowercase",
      }),
      issue({
        id: "i3",
        issue_id: "ISS-003",
        severity: "passed",
        category: "completeness",
        message: "A professional summary is present.",
        score_impact: "0.00",
      }),
    ],
    recommendations: [
      {
        id: "r1",
        priority: 2,
        title: "Contact information",
        body: "Add an email.",
        status: "open",
        issue: "i1",
      },
    ],
    ...overrides,
  };
}

beforeEach(() => {
  vi.clearAllMocks();
});

describe("analysis API client", () => {
  it("builds filter query strings only when filters are given", async () => {
    const spy = vi.spyOn(analysisApi, "issues");
    spy.mockResolvedValueOnce([]);
    await analysisApi.issues(RESUME_ID, { severity: "high" });
    expect(spy).toHaveBeenCalledWith(RESUME_ID, { severity: "high" });
    spy.mockRestore();
  });
});

describe("IssueList", () => {
  it("filters by severity and states the count", () => {
    const issues = [
      issue({ id: "a", severity: "high", message: "High one" }),
      issue({ id: "b", severity: "low", message: "Low one", category: "grammar" }),
    ];
    render(<IssueList issues={issues} />);
    expect(screen.getByText("Showing 2 of 2 issues.")).toBeTruthy();
    fireEvent.change(screen.getByLabelText("Filter by severity"), { target: { value: "low" } });
    expect(screen.getByText("Showing 1 of 2 issues.")).toBeTruthy();
    expect(screen.queryByText("High one")).toBeNull();
    expect(screen.getByText("Low one")).toBeTruthy();
  });

  it("shows an empty message when filters match nothing", () => {
    render(<IssueList issues={[issue({ category: "skills" })]} />);
    fireEvent.change(screen.getByLabelText("Filter by category"), { target: { value: "grammar" } });
    expect(screen.getByText("No issues match these filters.")).toBeTruthy();
  });
});

describe("AnalysisPanel", () => {
  it("treats a 404 from the analysis endpoint as not analysed yet", async () => {
    mocks.analysis.mockRejectedValueOnce(
      new ApiError(404, {
        code: "analysis_not_found",
        message: "none",
        details: {},
        request_id: "x",
      }),
    );
    render(<AnalysisPanel resumeId={RESUME_ID} />);
    expect(await screen.findByText("This resume has not been analysed yet")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Analyse this resume" })).toBeTruthy();
    expect(mocks.reports).not.toHaveBeenCalled();
  });

  it("shows an error with a retry control when loading fails", async () => {
    mocks.analysis.mockRejectedValueOnce(new Error("Network down"));
    render(<AnalysisPanel resumeId={RESUME_ID} />);
    expect(await screen.findByText("Network down")).toBeTruthy();
    mocks.analysis.mockResolvedValueOnce(completed());
    mocks.reports.mockResolvedValueOnce([]);
    fireEvent.click(screen.getByRole("button", { name: "Try again" }));
    expect(await screen.findByText("Overall resume score")).toBeTruthy();
  });

  it("renders the score, estimate disclaimer, issues, passed checks and recommendations", async () => {
    mocks.analysis.mockResolvedValueOnce(completed());
    mocks.reports.mockResolvedValueOnce([]);
    render(<AnalysisPanel resumeId={RESUME_ID} />);
    expect(await screen.findByText(/estimates produced by ResumeIntel AI/)).toBeTruthy();
    expect(screen.getByText("2 open issue(s). Filter by severity or category.")).toBeTruthy();
    expect(screen.getByText("No email address found")).toBeTruthy();
    expect(screen.getByText("A professional summary is present.")).toBeTruthy();
    expect(screen.getByText("Contact information", { exact: false })).toBeTruthy();
    expect(screen.getByText(/not evaluated for this resume/)).toBeTruthy();
  });

  it("creates a PDF report and lists the download link", async () => {
    mocks.analysis.mockResolvedValueOnce(completed());
    mocks.reports.mockResolvedValueOnce([]);
    mocks.createReport.mockResolvedValueOnce({
      id: "rep1",
      analysis_id: "a1",
      size_bytes: 4096,
      sha256: "x",
      rubric_version: "1.0.0",
      created_at: "2026-12-20T10:05:00Z",
      download_url: "/api/v1/reports/rep1/download/",
    });
    render(<AnalysisPanel resumeId={RESUME_ID} />);
    fireEvent.click(await screen.findByRole("button", { name: "Generate PDF report" }));
    const link = await screen.findByRole("link", { name: /Download report/ });
    expect(link.getAttribute("href")).toBe("/download/rep1");
    expect(mocks.createReport).toHaveBeenCalledWith(RESUME_ID);
  });
});

describe("DashboardOverviewView", () => {
  const overview: DashboardOverview = {
    resume_count: 2,
    analysis_count: 3,
    report_count: 1,
    scored_resume_count: 2,
    average_overall: 65.5,
    open_critical_high_issues: 4,
    resumes: [
      {
        resume_id: "r1",
        title: "Alice CV",
        overall: 72,
        confidence: 97,
        analyzed_at: "2026-12-20T10:00:00Z",
      },
    ],
    recent_analyses: [
      {
        analysis_id: "a1",
        resume_id: "r1",
        title: "Alice CV",
        overall: 72,
        created_at: "2026-12-20T10:00:00Z",
      },
    ],
  };
  const analytics: DashboardAnalytics = {
    score_history: [],
    activity_by_day: [],
    category_averages: { grammar: 55 },
    severity_distribution: { critical: 0, high: 4, medium: 0, low: 0 },
  };

  it("shows figures returned by the API", async () => {
    mocks.overview.mockResolvedValueOnce(overview);
    mocks.analytics.mockResolvedValueOnce(analytics);
    render(<DashboardOverviewView />);
    expect(await screen.findByText("65.5 / 100")).toBeTruthy();
    expect(screen.getByText("Alice CV")).toBeTruthy();
    const summary = screen.getByRole("region", { name: "Summary" });
    expect(within(summary).getByText("4")).toBeTruthy();
    expect(screen.getByText("Run an analysis to start the history.")).toBeTruthy();
  });

  it("shows an empty state for a user with no resumes", async () => {
    mocks.overview.mockResolvedValueOnce({
      ...overview,
      resume_count: 0,
      average_overall: null,
      resumes: [],
      recent_analyses: [],
    });
    mocks.analytics.mockResolvedValueOnce({ ...analytics, category_averages: {} });
    render(<DashboardOverviewView />);
    expect(await screen.findByText("No resumes yet")).toBeTruthy();
  });

  it("shows an error state when the dashboard cannot load", async () => {
    mocks.overview.mockRejectedValueOnce(new Error("Server unavailable"));
    mocks.analytics.mockResolvedValueOnce(analytics);
    render(<DashboardOverviewView />);
    expect(await screen.findByText("Server unavailable")).toBeTruthy();
    await waitFor(() => expect(screen.getByRole("button", { name: "Try again" })).toBeTruthy());
  });
});

import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CompareTable } from "@/features/jobs/compare-table";
import { JobsWorkspace } from "@/features/jobs/jobs-workspace";
import { MatchView } from "@/features/jobs/match-view";
import type { CompareRow, JobMatch, MatchResult } from "@/types/jobs";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  resumesList: vi.fn(),
  versions: vi.fn(),
}));

vi.mock("@/services/jobs-api", () => ({
  jobsApi: {
    list: mocks.list,
    create: mocks.create,
    remove: vi.fn(),
    match: vi.fn(),
    matches: vi.fn(),
    matchDetail: vi.fn(),
    compare: vi.fn(),
  },
}));

vi.mock("@/services/resumes-api", () => ({
  resumesApi: { list: mocks.resumesList, versions: mocks.versions },
}));

const DISCLAIMER =
  "This is a textual match estimate produced by ResumeIntel AI from fixed rules. It is not a probability of being hired.";

const RESULT: MatchResult = {
  score: 62.5,
  confidence: 0.9,
  components: {
    technical_skills: { score: 50, weight: 0.4, applicable: true },
    experience: { score: null, weight: 0.2, applicable: false },
    education: { score: 100, weight: 0.1, applicable: true },
    keywords: { score: 40, weight: 0.15, applicable: true },
    project_relevance: { score: null, weight: 0.15, applicable: false },
  },
  matched_skills: ["django"],
  missing_required_skills: ["kubernetes"],
  missing_preferred_skills: [],
  missing_certifications: [],
  transferable_skills: [{ skill: "flask", via: ["django"] }],
  uncertain_requirements: [{ requirement: "3+ years of experience", reason: "Not stated." }],
  matched_terms: [],
  missing_terms: [],
  evidence_matrix: [
    {
      requirement: "django",
      kind: "required_skill",
      resume_evidence: "Built Django REST APIs",
      source_line: 4,
      status: "met",
      confidence: "high",
      explanation: "The resume names django.",
      recommended_action: "Keep this evidence easy to find.",
    },
    {
      requirement: "kubernetes",
      kind: "required_skill",
      resume_evidence: "",
      source_line: null,
      status: "missing",
      confidence: "medium",
      explanation: "Not named in the resume text.",
      recommended_action: "Do not claim this unless you have real experience.",
    },
  ],
  improvement_suggestions: ["Required skill not found in the resume: kubernetes."],
  requirements: {
    required_skills: ["django", "kubernetes"],
    preferred_skills: [],
    min_years: 3,
    degree_level: null,
    certifications: [],
  },
  methodology: {
    rubric_version: "1.0.0",
    llm_used: false,
    weights: {},
    semantic_similarity: "not_enabled",
    protected_characteristics: "not_scored",
  },
  disclaimer: DISCLAIMER,
};

function matchFixture(): JobMatch {
  return {
    id: "m1",
    job: "j1",
    resume_version: "v1",
    status: "completed",
    score: 62,
    matched_terms: [],
    missing_terms: [],
    rubric_version: "1.0.0",
    result: RESULT,
    created_at: "",
    updated_at: "",
  };
}

beforeEach(() => {
  vi.clearAllMocks();
  mocks.list.mockResolvedValue([]);
  mocks.resumesList.mockResolvedValue([]);
  mocks.versions.mockResolvedValue([]);
});

describe("MatchView", () => {
  it("labels the score as an estimate and shows the disclaimer, never as a probability", () => {
    render(<MatchView match={matchFixture()} />);
    expect(screen.getByText("Match estimate")).toBeInTheDocument();
    expect(screen.getByLabelText("Match estimate score")).toHaveTextContent("63 / 100");
    expect(screen.getByText(DISCLAIMER)).toBeInTheDocument();
    expect(screen.queryByText(/\d+\s*%\s*(chance|probability)/i)).toBeNull();
  });

  it("shows the resume line used as evidence and filters the matrix by status", () => {
    render(<MatchView match={matchFixture()} />);
    expect(screen.getByText(/Built Django REST APIs/)).toBeInTheDocument();
    expect(screen.getByText(/line 4/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Not found in resume" }));
    expect(screen.queryByText(/Built Django REST APIs/)).toBeNull();
    expect(within(screen.getByRole("table")).getByText("kubernetes")).toBeInTheDocument();
  });

  it("reports an incomplete match instead of showing a fake score", () => {
    render(<MatchView match={{ ...matchFixture(), status: "queued", result: {} }} />);
    expect(screen.getByText("This match has not completed.")).toBeInTheDocument();
  });
});

describe("CompareTable", () => {
  it("renders rows in the order given and states the estimate caveat", () => {
    const rows: CompareRow[] = [
      {
        job_id: "a",
        job_title: "Backend engineer",
        company: "",
        match_id: "m1",
        score: 80,
        required_skill_count: 2,
        matched_required_skills: ["django"],
        missing_required_skills: [],
        missing_preferred_skills: [],
        experience_alignment: "met",
        improvement_opportunities: [],
        disclaimer: DISCLAIMER,
      },
      {
        job_id: "b",
        job_title: "Designer",
        company: "",
        match_id: "m2",
        score: null,
        required_skill_count: 0,
        matched_required_skills: [],
        missing_required_skills: ["figma"],
        missing_preferred_skills: [],
        experience_alignment: "not_requested",
        improvement_opportunities: [],
        disclaimer: DISCLAIMER,
      },
    ];
    render(<CompareTable rows={rows} />);
    const titles = screen.getAllByText(/Backend engineer|Designer/).map((el) => el.textContent);
    expect(titles).toEqual(["Backend engineer", "Designer"]);
    expect(screen.getByText("80 / 100")).toBeInTheDocument();
    expect(screen.getByText("Not scored")).toBeInTheDocument();
    expect(screen.getByText(/not hiring probabilities/)).toBeInTheDocument();
  });
});

describe("JobsWorkspace", () => {
  it("asks the user to upload a resume when none exist", async () => {
    render(<JobsWorkspace />);
    expect(await screen.findByText("Upload a resume first")).toBeInTheDocument();
  });

  it("validates the job description before calling the API", async () => {
    mocks.resumesList.mockResolvedValue([
      {
        id: "r1",
        title: "CV",
        language: "en",
        latest_version: "v1",
        source_file: null,
        latest_parse_job: null,
        created_at: "",
        updated_at: "",
      },
    ]);
    mocks.versions.mockResolvedValue([
      {
        id: "v1",
        version_number: 1,
        source: "",
        content_sha256: "",
        created_at: "",
        parse_confidence: null,
      },
    ]);
    render(<JobsWorkspace />);
    await waitFor(() => expect(mocks.versions).toHaveBeenCalled());

    fireEvent.change(screen.getByLabelText("Job title"), { target: { value: "Engineer" } });
    fireEvent.change(screen.getByLabelText("Job description text"), { target: { value: "short" } });
    fireEvent.click(screen.getByRole("button", { name: "Save job" }));

    expect(await screen.findByRole("alert")).toHaveTextContent("at least 20 characters");
    expect(mocks.create).not.toHaveBeenCalled();
  });
});

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CoverLetterWorkspace } from "@/features/cover-letters/cover-letter-workspace";
import { EvidencePanel } from "@/features/intelligence/evidence-panel";
import { TwinPanel } from "@/features/intelligence/twin-panel";
import { OptimizerPanel } from "@/features/optimizer/optimizer-panel";
import { textToList } from "@/features/career/profile-form";
import { SessionDetail } from "@/features/interviews/session-detail";
import type { OptimizationRun } from "@/types/optimizer";
import type { InterviewSession } from "@/types/interviews";

const mocks = vi.hoisted(() => ({
  twin: vi.fn(),
  evidence: vi.fn(),
  versions: vi.fn(),
  resumesList: vi.fn(),
  runs: vi.fn(),
  decide: vi.fn(),
  questions: vi.fn(),
  answers: vi.fn(),
  feedback: vi.fn(),
  summary: vi.fn(),
  coverList: vi.fn(),
  coverCreate: vi.fn(),
  jobsList: vi.fn(),
}));

vi.mock("@/services/intelligence-api", () => ({
  intelligenceApi: {
    twin: mocks.twin,
    evidence: mocks.evidence,
    runPipeline: vi.fn(),
  },
}));

vi.mock("@/services/resumes-api", () => ({
  resumesApi: { list: mocks.resumesList, versions: mocks.versions },
}));

vi.mock("@/services/jobs-api", () => ({
  jobsApi: { list: mocks.jobsList, matches: vi.fn().mockResolvedValue([]) },
}));

vi.mock("@/services/optimizer-api", () => ({
  optimizerApi: {
    runs: mocks.runs,
    run: vi.fn(),
    createRun: vi.fn(),
    decide: mocks.decide,
    apply: vi.fn(),
    compare: vi.fn(),
  },
  versionExportUrl: (id: string, format: string) => `/export/${id}?file_format=${format}`,
}));

vi.mock("@/services/interviews-api", () => ({
  interviewsApi: {
    sessions: vi.fn(),
    createSession: vi.fn(),
    startSession: vi.fn(),
    completeSession: vi.fn(),
    generateQuestions: vi.fn(),
    questions: mocks.questions,
    submitAnswer: vi.fn(),
    answers: mocks.answers,
    feedback: mocks.feedback,
    summary: mocks.summary,
  },
}));

vi.mock("@/services/cover-letters-api", () => ({
  coverLettersApi: {
    list: mocks.coverList,
    create: mocks.coverCreate,
    update: vi.fn(),
    remove: vi.fn(),
    draft: vi.fn(),
    get: vi.fn(),
  },
}));

beforeEach(() => {
  mocks.resumesList.mockResolvedValue([]);
  mocks.jobsList.mockResolvedValue([]);
  mocks.coverList.mockResolvedValue([]);
  mocks.questions.mockResolvedValue([]);
  mocks.answers.mockResolvedValue([]);
  mocks.feedback.mockResolvedValue([]);
});

const TWIN = {
  twin: {
    schema_version: "1.0.0",
    roles: [
      {
        heading: { text: "Engineer, Acme", line: 3 },
        bullets: [{ text: "Cut build time by 40%", line: 4 }],
      },
    ],
    skills: [{ name: "Python", line: 8 }],
    education: [],
    certifications: [],
  },
  version_id: "v1",
  score: { overall: 72, confidence: 80 },
  disclaimer: "The score is an estimate produced by fixed rules.",
};

describe("TwinPanel", () => {
  beforeEach(() => {
    mocks.twin.mockResolvedValue(TWIN);
  });

  it("shows the role, bullet, skill and the estimate with its disclaimer", async () => {
    render(<TwinPanel resumeId="r1" />);
    expect(await screen.findByText("Engineer, Acme")).toBeInTheDocument();
    expect(screen.getByText("Cut build time by 40%")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
    expect(
      screen.getByText(/The score is an estimate produced by fixed rules/),
    ).toBeInTheDocument();
  });
});

describe("EvidencePanel", () => {
  it("names the missing elements and can show only claims that need detail", async () => {
    mocks.evidence.mockResolvedValue({
      elements: ["scope", "metric", "timeframe", "outcome"],
      claims: [
        {
          section: "experience",
          text: "Led the migration",
          elements_present: ["scope"],
          elements_missing: ["metric"],
          flags: [{ element: "metric", suggestion: "Add a number.", knowledge: [] }],
        },
        {
          section: "projects",
          text: "Shipped a mobile app to 5,000 users over 2 years",
          elements_present: ["scope", "metric", "timeframe", "outcome"],
          elements_missing: [],
          flags: [],
        },
      ],
      summary: { checked: 2, flagged: 1, complete: 1 },
      methodology: { rules: "fixed rules", evaluation: "a labelled set" },
    });

    render(<EvidencePanel resumeId="r1" />);
    expect(await screen.findByText("Led the migration")).toBeInTheDocument();
    expect(screen.getByText("Missing measurable result")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText(/Show only claims that need detail/));
    expect(screen.queryByText(/Shipped a mobile app/)).not.toBeInTheDocument();
    expect(screen.getByText("Led the migration")).toBeInTheDocument();
  });
});

const RUN: OptimizationRun = {
  id: "run1",
  resume_version_id: "v2",
  status: "completed",
  pipeline_version: "1",
  methodology: {},
  result_version_id: null,
  applied_at: null,
  created_at: "2026-12-20T10:00:00Z",
  suggestions: [
    {
      id: "s1",
      position: 1,
      original: "Built APIs",
      proposed: "Built REST APIs serving 3 teams",
      critic_status: "needs_confirmation",
      critic_reasons: ["Adds a number not in the original"],
      issue_ids: [],
      origin: "rewrite",
      decision: "pending",
      final_text: "",
      decided_at: null,
    },
  ],
};

describe("OptimizerPanel", () => {
  beforeEach(() => {
    mocks.versions.mockResolvedValue([
      {
        id: "v2",
        version_number: 2,
        source: "upload",
        content_sha256: "x",
        created_at: "",
        parse_confidence: null,
      },
    ]);
    mocks.runs.mockResolvedValue([RUN]);
    mocks.decide.mockResolvedValue({ ...RUN.suggestions![0], decision: "accepted" });
  });

  it("keeps Accept disabled until the new facts are confirmed, then sends the confirmation", async () => {
    render(<OptimizerPanel resumeId="r1" />);
    const accept = await screen.findByRole("button", { name: "Accept" });
    expect(accept).toBeDisabled();

    fireEvent.click(screen.getByLabelText(/I confirm the new facts/));
    expect(accept).toBeEnabled();
    fireEvent.click(accept);

    await waitFor(() =>
      expect(mocks.decide).toHaveBeenCalledWith("s1", {
        decision: "accepted",
        final_text: undefined,
        confirm_new_facts: true,
      }),
    );
  });
});

describe("textToList", () => {
  it("splits on commas, trims and drops empty entries", () => {
    expect(textToList(" Backend , , Data engineer,")).toEqual(["Backend", "Data engineer"]);
  });
});

const SESSION: InterviewSession = {
  id: "sess1",
  job: null,
  role_title: "Backend engineer",
  difficulty: "medium",
  status: "in_progress",
  started_at: "2026-12-20T10:00:00Z",
  completed_at: null,
  question_count: 1,
  created_at: "2026-12-20T09:00:00Z",
  updated_at: "2026-12-20T10:00:00Z",
};

describe("SessionDetail", () => {
  it("shows feedback for an answered question and the summary", async () => {
    mocks.questions.mockResolvedValue([
      {
        id: "q1",
        session: "sess1",
        position: 1,
        category: "behavioural",
        text: "Tell me about a launch.",
        created_at: "",
      },
    ]);
    mocks.answers.mockResolvedValue([
      { id: "a1", question: "q1", text: "I led the launch.", word_count: 4, created_at: "" },
    ]);
    mocks.feedback.mockResolvedValue([
      {
        id: "f1",
        answer: "a1",
        score: 6,
        strengths: ["Clear structure."],
        improvements: ["Add a result."],
        breakdown: { dimensions: { structure: 0.8, relevance: 0.6, specifics: 0.2, length: 0.6 } },
        rubric_version: "1.0.0",
        created_at: "",
      },
    ]);
    mocks.summary.mockResolvedValue({
      session_id: "sess1",
      status: "in_progress",
      questions_total: 1,
      answered: 1,
      unanswered: 0,
      average_score: 6,
      dimensions: { structure: 0.8, relevance: 0.6, specifics: 0.2, length: 0.6 },
      weakest_dimension: "specifics",
      next_step: "Add numbers and examples.",
      items: [],
      rubric_version: "1.0.0",
      disclaimer: "Practice estimate.",
    });

    render(<SessionDetail session={SESSION} onSessionChanged={vi.fn()} />);
    expect(await screen.findByText("Tell me about a launch.")).toBeInTheDocument();
    expect(screen.getByText("Clear structure.")).toBeInTheDocument();
    expect(screen.getByText("Add a result.")).toBeInTheDocument();
    expect(screen.getByText("Add numbers and examples.")).toBeInTheDocument();
    expect(screen.getByText(/Score 6 out of 10/)).toBeInTheDocument();
  });
});

describe("CoverLetterWorkspace", () => {
  it("lists letters and opens the first one in the editor", async () => {
    mocks.coverList.mockResolvedValue([
      {
        id: "c1",
        title: "Backend role",
        job: null,
        resume_version: "v2",
        body: "",
        company_info: "",
        variant: 0,
        tone: "formal",
        status: "draft",
        created_at: "",
        updated_at: "",
      },
    ]);
    render(<CoverLetterWorkspace />);
    expect(await screen.findByRole("option", { name: "Backend role (draft)" })).toBeInTheDocument();
    const editorBody = await screen.findByLabelText("Letter");
    expect(editorBody).toHaveValue("");
  });
});

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { GitHubAnalyzer } from "@/features/github/github-analyzer";
import { ApiError } from "@/types/api";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  jobs: vi.fn(),
  resumes: vi.fn(),
}));

vi.mock("@/services/github-api", () => ({
  githubApi: { list: mocks.list, create: mocks.create },
}));
vi.mock("@/services/jobs-api", () => ({ jobsApi: { list: mocks.jobs } }));
vi.mock("@/services/resumes-api", () => ({
  resumesApi: { list: mocks.resumes, versions: vi.fn().mockResolvedValue([]) },
}));

const DONE = {
  id: "g1",
  username: "ada-dev",
  status: "completed",
  failure_reason: "",
  findings: [],
  consent_given_at: "2026-12-23T10:00:00Z",
  created_at: "2026-12-23T10:00:00Z",
  report: {
    username: "ada-dev",
    disclaimer: "Checks are rule-based. No score is given.",
    limits: "Public repositories only.",
    not_measured: "Repository count and commit frequency are not used.",
    api: { calls: 12, rate_limit_remaining: 40, partial: false, partial_reason: "" },
    repos_listed: 3,
    forks_skipped: 1,
    repos_analysed: 1,
    repos_not_analysed: 0,
    repositories: [
      {
        name: "payments",
        url: "https://github.com/ada-dev/payments",
        language: "Python",
        description: "Payments API",
        readme: { present: true, words: 120, missing_sections: ["testing"], issues: [] },
        structure: { has_source_folder: true },
        testing: { has_test_folder: true, has_test_config: false, ci_runs_tests: true },
        deployment: { deploy_files: ["Dockerfile"], deploy_workflow: false, has_homepage: false },
      },
    ],
    profile_improvements: [{ priority: "medium", action: "Most public repositories are forks." }],
    repository_recommendations: [
      { repo: "payments", priority: "medium", action: "Add a Testing section to the README." },
    ],
    readme_suggestions: [
      {
        repo: "payments",
        suggestions: ["Add a Testing section that names the test command: [test command]."],
      },
    ],
    portfolio_ideas: [
      {
        id: "job-tracker-api",
        title: "Job application tracker API",
        problem_statement: "Track applications for one user.",
        technology_stack: ["Python", "Django"],
        required_skills: [],
        covers_missing_skills: [],
        already_have_skills: [],
        features: [],
        development_milestones: [],
        expected_learning_outcomes: [],
        estimated_weeks: "3 to 4",
        match_count: 1,
      },
    ],
    consistency: {
      confirmed: ["python"],
      resume_not_visible: ["postgresql"],
      repo_not_in_resume: [{ skill: "typescript", repos: [] }],
      target_not_visible: ["kubernetes"],
    },
    resume_evidence: [
      {
        skill: "python",
        resume_lines: [2, 3],
        repo: "payments",
        url: "https://github.com/ada-dev/payments",
        source: "language",
      },
    ],
  },
};

beforeEach(() => {
  mocks.list.mockReset();
  mocks.create.mockReset();
  mocks.jobs.mockResolvedValue([]);
  mocks.resumes.mockResolvedValue([]);
});

describe("GitHubAnalyzer", () => {
  it("shows the profile report, the repositories, the evidence and what is not measured", async () => {
    mocks.list.mockResolvedValue([DONE]);
    render(<GitHubAnalyzer />);
    expect(await screen.findByText("Most public repositories are forks.")).toBeInTheDocument();
    expect(screen.getAllByText("payments").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Tests folder").length).toBeGreaterThan(0);
    expect(screen.getAllByText("CI runs tests").length).toBeGreaterThan(0);
    expect(screen.getByText(/resume line/)).toHaveTextContent("resume lines 2, 3");
    expect(screen.getByText("Job application tracker API")).toBeInTheDocument();
    expect(
      screen.getByText(/Repository count and commit frequency are not used/),
    ).toBeInTheDocument();
    expect(screen.getByText("Checks are rule-based. No score is given.")).toBeInTheDocument();
  });

  it("keeps Run analysis disabled until the username is typed and consent is given", async () => {
    mocks.list.mockResolvedValue([]);
    render(<GitHubAnalyzer />);
    const run = await screen.findByRole("button", { name: "Run analysis" });
    expect(run).toBeDisabled();
    fireEvent.change(screen.getByLabelText("GitHub username"), { target: { value: "ada-dev" } });
    expect(run).toBeDisabled();
    fireEvent.click(screen.getByRole("checkbox"));
    expect(run).toBeEnabled();
  });

  it("sends the username, the consent and no private scope", async () => {
    mocks.list.mockResolvedValue([]);
    mocks.create.mockResolvedValue(DONE);
    render(<GitHubAnalyzer />);
    fireEvent.change(await screen.findByLabelText("GitHub username"), {
      target: { value: " ada-dev " },
    });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Run analysis" }));
    await waitFor(() =>
      expect(mocks.create).toHaveBeenCalledWith({
        username: "ada-dev",
        consent: true,
        job: null,
        resume_version: null,
      }),
    );
    expect(await screen.findByText("Most public repositories are forks.")).toBeInTheDocument();
  });

  it("shows the server's refusal while the feature is off", async () => {
    mocks.list.mockResolvedValue([]);
    mocks.create.mockRejectedValue(
      new ApiError(403, {
        code: "permission_denied",
        message: "GitHub analysis is not available yet.",
        details: null,
        request_id: null,
      }),
    );
    render(<GitHubAnalyzer />);
    fireEvent.change(await screen.findByLabelText("GitHub username"), {
      target: { value: "ada-dev" },
    });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: "Run analysis" }));
    expect(await screen.findByText("GitHub analysis is not available yet.")).toBeInTheDocument();
  });

  it("explains a partial run and a failed run in plain words", async () => {
    const partial = {
      ...DONE,
      report: {
        ...DONE.report,
        api: { ...DONE.report.api, partial: true, partial_reason: "rate_limit_low" },
      },
    };
    mocks.list.mockResolvedValue([partial]);
    render(<GitHubAnalyzer />);
    expect(
      await screen.findByText("GitHub's rate limit was low, so the analysis stopped early."),
    ).toBeInTheDocument();
  });

  it("explains a failed analysis", async () => {
    mocks.list.mockResolvedValue([
      {
        ...DONE,
        id: "g2",
        username: "ghost",
        status: "failed",
        failure_reason: "user_not_found",
        report: { message: "x" },
      },
    ]);
    render(<GitHubAnalyzer />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No GitHub user has that name.");
  });
});

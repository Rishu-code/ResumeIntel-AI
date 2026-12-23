import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { LearningPlanPanel, parseSkills } from "@/features/career/learning-plan-panel";

const mocks = vi.hoisted(() => ({
  matches: vi.fn(),
  jobs: vi.fn(),
  build: vi.fn(),
}));

vi.mock("@/services/jobs-api", () => ({
  jobsApi: { matches: mocks.matches, list: mocks.jobs },
}));

vi.mock("@/services/learning-plan-api", () => ({
  learningPlanApi: { build: mocks.build },
}));

const ESTIMATE = "Hours and weeks are estimates from fixed rules.";

const MATCH = {
  id: "m1",
  job: "j1",
  resume_version: "v1",
  status: "completed",
  score: 40,
  matched_terms: [],
  missing_terms: [],
  rubric_version: "1",
  result: {},
  created_at: "2026-12-20T10:00:00Z",
  updated_at: "2026-12-20T10:00:00Z",
};

function response(overrides: Record<string, unknown> = {}) {
  return {
    job_match: "m1",
    target_role: "Backend engineer",
    config: {
      duration_days: 30,
      study_hours_per_week: 5,
      experience_level: "junior",
      learning_style: "hands_on",
    },
    analysis: {
      existing_skills: ["python"],
      missing_mandatory_skills: ["docker"],
      missing_preferred_skills: [],
      transferable_skills: ["postgresql"],
      skills_requiring_improvement: [],
      supporting_skills: ["linux"],
      transferable_via: {},
    },
    radar: [
      { skill: "python", level: 1 },
      { skill: "docker", level: 0 },
    ],
    dependency_graph: { nodes: ["linux", "docker"], edges: [{ from: "linux", to: "docker" }] },
    plan: {
      duration_days: 30,
      estimate_note: ESTIMATE,
      beyond_plan: [{ skill: "kubernetes", estimated_hours_left: 6 }],
      unattached_projects: [],
      weeks: [
        {
          week: 1,
          estimated_hours: 5,
          objective: "Learn and practise linux.",
          learning_items: [
            {
              skill: "linux",
              kind: "prerequisite",
              estimated_hours: 8,
              prerequisites: [],
              learning_resources: [],
              resources_note: "No verified learning resource yet.",
              exercises: ["Exercise 1: write a small program that uses linux."],
              assessment: "Self-check: explain linux in your own words.",
              interview_prep: "Be ready to say how you have used linux.",
            },
          ],
          portfolio_projects: [],
          milestones: ["Finished linux"],
        },
      ],
    },
    projects: [
      {
        id: "job-tracker-api",
        title: "Job application tracker API",
        problem_statement: "Track applications.",
        technology_stack: ["Python", "Django"],
        required_skills: ["django", "docker"],
        covers_missing_skills: ["docker"],
        already_have_skills: ["django"],
        features: ["Create applications"],
        development_milestones: ["Model the data"],
        expected_learning_outcomes: ["Design a schema"],
        estimated_weeks: "3 to 4",
        match_count: 1,
      },
    ],
    disclaimer: "Plans and estimates are produced by fixed rules.",
    ...overrides,
  };
}

describe("parseSkills", () => {
  it("trims, drops blanks and removes repeats", () => {
    expect(parseSkills(" Python, sql ,, python , Docker ")).toEqual(["Python", "sql", "Docker"]);
  });

  it("keeps at most 60 names", () => {
    const many = Array.from({ length: 80 }, (_, i) => `skill${i}`).join(",");
    expect(parseSkills(many)).toHaveLength(60);
  });
});

describe("LearningPlanPanel", () => {
  beforeEach(() => {
    mocks.matches.mockReset();
    mocks.jobs.mockReset();
    mocks.build.mockReset();
    mocks.jobs.mockResolvedValue([{ id: "j1", title: "Backend engineer", company: "" }]);
  });

  it("explains when there is no finished match", async () => {
    mocks.matches.mockResolvedValue([{ ...MATCH, status: "queued" }]);
    render(<LearningPlanPanel />);
    expect(await screen.findByText("No finished job match yet")).toBeInTheDocument();
    expect(mocks.build).not.toHaveBeenCalled();
  });

  it("builds a plan and shows the estimate note, weeks, radar and projects", async () => {
    mocks.matches.mockResolvedValue([MATCH]);
    mocks.build.mockResolvedValue(response());
    render(<LearningPlanPanel />);
    fireEvent.change(await screen.findByLabelText("Skills you already have (optional)"), {
      target: { value: "python, git" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Build plan" }));

    expect(await screen.findByText(/Week 1/)).toBeInTheDocument();
    expect(mocks.build).toHaveBeenCalledWith({
      job_match: "m1",
      duration_days: 30,
      study_hours_per_week: 5,
      experience_level: "junior",
      learning_style: "hands_on",
      existing_skills: ["python", "git"],
      target_role: "",
    });
    expect(screen.getAllByText(ESTIMATE).length).toBeGreaterThan(0);
    expect(screen.getByRole("img", { name: /Skill radar/ })).toBeInTheDocument();
    expect(screen.getByText("Job application tracker API")).toBeInTheDocument();
    expect(screen.getByText("Not fitted into this plan")).toBeInTheDocument();
    expect(screen.getByText("No verified learning resource yet.")).toBeInTheDocument();
  });

  it("refuses study hours outside 1 to 40 without calling the API", async () => {
    mocks.matches.mockResolvedValue([MATCH]);
    render(<LearningPlanPanel />);
    fireEvent.change(await screen.findByLabelText("Study hours per week"), {
      target: { value: "41" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Build plan" }));
    expect(
      await screen.findByText("Study hours must be a whole number from 1 to 40."),
    ).toBeInTheDocument();
    expect(mocks.build).not.toHaveBeenCalled();
  });

  it("shows the server's message when the plan cannot be built", async () => {
    mocks.matches.mockResolvedValue([MATCH]);
    mocks.build.mockRejectedValue(new Error("Choose 30, 60, 90 or 180 days."));
    render(<LearningPlanPanel />);
    fireEvent.click(await screen.findByRole("button", { name: "Build plan" }));
    await waitFor(() =>
      expect(screen.getByText("Choose 30, 60, 90 or 180 days.")).toBeInTheDocument(),
    );
  });
});

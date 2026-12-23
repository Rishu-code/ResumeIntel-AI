import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { RecruiterSimulationPanel } from "@/features/recruiter/recruiter-simulation-panel";
import type { RecruiterResult, RecruiterSimulation } from "@/types/interview-practice";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  run: vi.fn(),
  remove: vi.fn(),
}));

vi.mock("@/services/interview-practice-api", () => ({
  recruiterApi: { list: mocks.list, run: mocks.run, remove: mocks.remove },
}));

vi.mock("@/features/shared/pickers", () => ({
  JobPicker: () => null,
  VersionPicker: ({ onChange }: { onChange: (id: string) => void }) => (
    <button type="button" onClick={() => onChange("v1")}>
      Choose resume version
    </button>
  ),
}));

const DISCLAIMER =
  "AI simulation for practice. This is not an actual hiring decision, and no recruiter or employer has reviewed this resume. Nothing here predicts whether you will be hired.";

function result(overrides: Partial<RecruiterResult> = {}): RecruiterResult {
  return {
    mode: "technical",
    mode_label: "Technical recruiter",
    disclaimer: DISCLAIMER,
    recruiter_version: "1.0.0",
    first_impression: ["A technical recruiter looks for named tools."],
    resume_clarity: { level: "mixed", points: ["Sections are clear.", "Bullets vary in length."] },
    relevant_qualifications: {
      job_used: false,
      matched: [],
      missing_required: [],
      transferable: [],
      note: "No job description was selected, so qualifications are not compared with a job.",
    },
    strengths: [
      { text: "Experience, skills and education sections are easy to find.", lines: [2, 3] },
    ],
    potential_concerns: [
      { text: "Add a measurable result to bullets that describe outcomes.", lines: [7, 8] },
    ],
    interview_questions: ["Where have you used Docker in production?"],
    recommended_improvements: ["Show evidence for the required skills."],
    signals: { structure: 1, metrics: 0.33 },
    scope_note: "Signals are measurements of the text, not scores of the person.",
    ...overrides,
  };
}

function simulation(id: string, overrides: Partial<RecruiterResult> = {}): RecruiterSimulation {
  return {
    id,
    mode: "technical",
    resume_version: "v1",
    job: null,
    result: result(overrides),
    rubric_version: "1.0.0",
    created_at: "2026-12-23T10:00:00Z",
  };
}

beforeEach(() => {
  mocks.list.mockResolvedValue([]);
});

afterEach(() => {
  vi.clearAllMocks();
});

describe("RecruiterSimulationPanel", () => {
  it("does not run until a resume version is chosen", async () => {
    render(<RecruiterSimulationPanel />);
    const run = await screen.findByRole("button", { name: /run simulation/i });
    expect(run).toBeDisabled();
    fireEvent.click(screen.getByRole("button", { name: /choose resume version/i }));
    expect(screen.getByRole("button", { name: /run simulation/i })).toBeEnabled();
  });

  it("runs the chosen recruiter and shows the result as an AI simulation, not a hiring decision", async () => {
    mocks.run.mockResolvedValue(simulation("s1"));
    render(<RecruiterSimulationPanel />);
    await screen.findByText(/no simulations yet/i);

    fireEvent.change(screen.getByLabelText(/recruiter/i), { target: { value: "technical" } });
    fireEvent.click(screen.getByRole("button", { name: /choose resume version/i }));
    fireEvent.click(screen.getByRole("button", { name: /run simulation/i }));

    expect(await screen.findByText("AI simulation, not a hiring decision")).toBeInTheDocument();
    expect(mocks.run).toHaveBeenCalledWith({ mode: "technical", resume_version: "v1", job: null });
    expect(
      screen.getByRole("heading", { name: /first impression \(technical recruiter\)/i }),
    ).toBeInTheDocument();
    expect(screen.getByText("Where have you used Docker in production?")).toBeInTheDocument();
  });

  it("shows the resume lines behind each strength and concern", async () => {
    mocks.run.mockResolvedValue(simulation("s1"));
    render(<RecruiterSimulationPanel />);
    await screen.findByText(/no simulations yet/i);
    fireEvent.click(screen.getByRole("button", { name: /choose resume version/i }));
    fireEvent.click(screen.getByRole("button", { name: /run simulation/i }));
    expect(await screen.findByText(/resume lines 7, 8/)).toBeInTheDocument();
    expect(screen.getByText(/resume lines 2, 3/)).toBeInTheDocument();
  });

  it("says when no job was compared", async () => {
    mocks.run.mockResolvedValue(simulation("s1"));
    render(<RecruiterSimulationPanel />);
    await screen.findByText(/no simulations yet/i);
    fireEvent.click(screen.getByRole("button", { name: /choose resume version/i }));
    fireEvent.click(screen.getByRole("button", { name: /run simulation/i }));
    expect(
      await screen.findByText(
        /no job description was selected, so qualifications are not compared/i,
      ),
    ).toBeInTheDocument();
  });

  it("shows a refusal from the server as an error", async () => {
    mocks.run.mockRejectedValue(new Error("This resume version has no text to simulate."));
    render(<RecruiterSimulationPanel />);
    await screen.findByText(/no simulations yet/i);
    fireEvent.click(screen.getByRole("button", { name: /choose resume version/i }));
    fireEvent.click(screen.getByRole("button", { name: /run simulation/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("no text to simulate");
  });

  it("lists past simulations and deletes one", async () => {
    mocks.list.mockResolvedValue([simulation("old")]);
    mocks.remove.mockResolvedValue(null);
    render(<RecruiterSimulationPanel />);

    expect(await screen.findByText(/Technical recruiter/)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /delete/i }));
    await waitFor(() => expect(mocks.remove).toHaveBeenCalledWith("old"));
    await waitFor(() => expect(screen.getByText(/no simulations yet/i)).toBeInTheDocument());
  });

  it("opens a past simulation's feedback", async () => {
    mocks.list.mockResolvedValue([
      simulation("old", { first_impression: ["Past first impression."] }),
    ]);
    render(<RecruiterSimulationPanel />);
    fireEvent.click(await screen.findByRole("button", { name: /^view/i }));
    expect(screen.getByText("Past first impression.")).toBeInTheDocument();
  });
});

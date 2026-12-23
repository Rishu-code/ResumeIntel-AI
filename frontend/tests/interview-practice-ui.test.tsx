import { fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { PracticeWorkspace } from "@/features/interviews/practice/practice-workspace";
import { ApiError } from "@/types/api";
import type { PracticeReport, PracticeState } from "@/types/interview-practice";

const mocks = vi.hoisted(() => ({
  start: vi.fn(),
  state: vi.fn(),
  answer: vi.fn(),
  complete: vi.fn(),
  feedback: vi.fn(),
  deleteTranscript: vi.fn(),
  history: vi.fn(),
  canListen: vi.fn(),
  canSpeak: vi.fn(),
  speak: vi.fn(),
  stopSpeaking: vi.fn(),
  requestMicrophone: vi.fn(),
}));

vi.mock("@/services/interview-practice-api", () => ({
  interviewPracticeApi: {
    start: mocks.start,
    state: mocks.state,
    answer: mocks.answer,
    complete: mocks.complete,
    feedback: mocks.feedback,
    deleteTranscript: mocks.deleteTranscript,
    history: mocks.history,
  },
}));

vi.mock("@/features/shared/pickers", () => ({
  JobPicker: () => null,
  VersionPicker: () => null,
}));

vi.mock("@/lib/speech", async (importOriginal) => {
  const actual = await importOriginal<typeof import("@/lib/speech")>();
  return {
    ...actual,
    canListen: mocks.canListen,
    canSpeak: mocks.canSpeak,
    speak: mocks.speak,
    stopSpeaking: mocks.stopSpeaking,
    requestMicrophone: mocks.requestMicrophone,
  };
});

const Q1 = "Tell me about a time you had to learn a tool quickly.";
const Q2 = "How would you approach learning Celery for this role?";
const EMPTY_HISTORY = {
  sessions: [],
  analytics: {
    completed_count: 0,
    average_score: null,
    dimensions: {},
    trend: [],
    best_session_id: null,
    weakest_session_id: null,
  },
  evaluation_version: "2.0.0",
  disclaimer: "Practice estimate.",
};

function question(id: string, position: number, text: string, answered = false) {
  return {
    id,
    position,
    category: "behavioral",
    text,
    skill: "",
    is_follow_up: false,
    answered,
  };
}

function makeState(overrides: Partial<PracticeState> = {}): PracticeState {
  const questions = overrides.questions ?? [question("q1", 1, Q1), question("q2", 2, Q2)];
  return {
    id: "i1",
    role_title: "Analyst",
    interview_type: "behavioral",
    difficulty: "medium",
    status: "in_progress",
    voice_enabled: false,
    voice_consent_at: null,
    transcript_deleted: false,
    time_limit_seconds: 120,
    follow_ups_allowed: true,
    questions,
    answered: 0,
    total: questions.length,
    current_question_id: "q1",
    started_at: "2026-12-23T10:00:00Z",
    completed_at: null,
    ...overrides,
  };
}

const FEEDBACK = {
  id: "f1",
  answer: "a1",
  score: 6,
  strengths: ["Your answer covers the situation, your action and the result."],
  improvements: ["Add a number or timeframe so the result can be checked."],
  breakdown: {
    dimensions: { relevance: 1, technical_coverage: null, completeness: 0.5, clarity: 0.8 },
    concept_check: null,
    outline: ["Open with a direct answer to: Tell me about a time", "Result: [the outcome]"],
    timed_out: false,
  },
  rubric_version: "2.0.0",
  created_at: "2026-12-23T10:05:00Z",
};

const REPORT: PracticeReport = {
  session_id: "i1",
  status: "completed",
  interview_type: "behavioral",
  difficulty: "medium",
  transcript_deleted: false,
  questions_total: 2,
  answered: 1,
  average_score: 6,
  dimensions: { relevance: 1, technical_coverage: 0, completeness: 0.5, clarity: 0.8 },
  weakest_dimension: "completeness",
  next_step: "Cover the situation, your task, your action and the result.",
  items: [
    {
      position: 1,
      category: "behavioral",
      question: Q1,
      skill: "",
      is_follow_up: false,
      answered: true,
      transcript: "I learned Docker over a weekend and shipped the fix.",
      score: 6,
      dimensions: { relevance: 1, completeness: 0.5, clarity: 0.8 },
      strengths: [],
      improvements: ["Add a number or timeframe so the result can be checked."],
      concept_check: null,
      outline: ["Result: [the outcome]"],
      timed_out: false,
    },
    {
      position: 2,
      category: "skill",
      question: Q2,
      skill: "celery",
      is_follow_up: false,
      answered: false,
      transcript: null,
      score: null,
      dimensions: null,
      strengths: [],
      improvements: [],
      concept_check: null,
      outline: null,
      timed_out: null,
    },
  ],
  evaluation_version: "2.0.0",
  disclaimer: "Practice estimate from fixed rules.",
};

beforeEach(() => {
  window.localStorage.clear();
  mocks.history.mockResolvedValue(EMPTY_HISTORY);
  mocks.canListen.mockReturnValue(false);
  mocks.canSpeak.mockReturnValue(false);
  mocks.requestMicrophone.mockResolvedValue("granted");
});

afterEach(() => {
  vi.clearAllMocks();
  window.localStorage.clear();
});

describe("setup and voice consent", () => {
  it("does not start a voice interview until consent is ticked", async () => {
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    const start = screen.getByRole("button", { name: /start interview/i });
    expect(start).toBeEnabled();

    fireEvent.click(screen.getByLabelText(/use my microphone/i));
    expect(screen.getByRole("button", { name: /start interview/i })).toBeDisabled();
    expect(screen.getByText(/tick the consent box/i)).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText(/i agree to voice answers/i));
    expect(screen.getByRole("button", { name: /start interview/i })).toBeEnabled();
  });

  it("explains what happens to audio and states that personality is not inferred", async () => {
    render(<PracticeWorkspace />);
    fireEvent.click(await screen.findByLabelText(/use my microphone/i));
    expect(screen.getByText(/ResumeIntel does not receive or store audio/i)).toBeInTheDocument();
    expect(screen.getByText(/does not infer personality, honesty/i)).toBeInTheDocument();
  });

  it("asks for a role title or a job before starting", async () => {
    render(<PracticeWorkspace />);
    expect(await screen.findByText(/give a role title or choose a job/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /start interview/i })).toBeDisabled();
  });

  it("starts an interview with the chosen settings and shows the first question", async () => {
    mocks.start.mockResolvedValue(makeState());
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    fireEvent.click(screen.getByRole("button", { name: /start interview/i }));

    expect(await screen.findByText(Q1)).toBeInTheDocument();
    expect(mocks.start).toHaveBeenCalledWith({
      role_title: "Analyst",
      interview_type: "behavioral",
      difficulty: "medium",
      job: null,
      resume_version: null,
      voice: false,
      voice_consent: false,
    });
    expect(window.localStorage.getItem("resumeintel.practice.session")).toBe("i1");
    expect(screen.getByText(/answered 0 of 2/i)).toBeInTheDocument();
    expect(screen.getByText(/time left: 2:00/i)).toBeInTheDocument();
  });
});

describe("answering", () => {
  async function startSession(state = makeState()) {
    mocks.start.mockResolvedValue(state);
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    fireEvent.click(screen.getByRole("button", { name: /start interview/i }));
    await screen.findByText(Q1);
  }

  it("keeps submit disabled until there is text", async () => {
    await startSession();
    expect(screen.getByRole("button", { name: /submit answer/i })).toBeDisabled();
    fireEvent.change(screen.getByLabelText(/your answer/i), { target: { value: "   " } });
    expect(screen.getByRole("button", { name: /submit answer/i })).toBeDisabled();
  });

  it("submits the answer, shows the score and moves on when Next is pressed", async () => {
    await startSession();
    mocks.answer.mockResolvedValue({
      answer_id: "a1",
      feedback: FEEDBACK,
      follow_up_added: false,
      all_answered: false,
      state: makeState({ answered: 1, current_question_id: "q2" }),
    });
    fireEvent.change(screen.getByLabelText(/your answer/i), {
      target: { value: "I learned it over a weekend." },
    });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));

    expect(await screen.findByText(/score 6\/10/i)).toBeInTheDocument();
    expect(mocks.answer).toHaveBeenCalledWith(
      "i1",
      expect.objectContaining({
        question: "q1",
        text: "I learned it over a weekend.",
        input_mode: "text",
      }),
    );
    expect(screen.getByText("Not measured")).toBeInTheDocument();
    expect(screen.queryByText(/follow-up question has been added/i)).not.toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /next question/i }));
    expect(await screen.findByText(Q2)).toBeInTheDocument();
  });

  it("says when a follow-up question was added", async () => {
    await startSession();
    mocks.answer.mockResolvedValue({
      answer_id: "a1",
      feedback: FEEDBACK,
      follow_up_added: true,
      all_answered: false,
      state: makeState({ answered: 1, current_question_id: "f1" }),
    });
    fireEvent.change(screen.getByLabelText(/your answer/i), { target: { value: "I fixed it." } });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));
    expect(await screen.findByText(/a follow-up question has been added/i)).toBeInTheDocument();
  });

  it("reloads the server state when an answer is refused as already saved", async () => {
    await startSession();
    mocks.answer.mockRejectedValue(
      new ApiError(409, {
        code: "already_answered",
        message: "This question already has an answer.",
        details: null,
        request_id: null,
      }),
    );
    mocks.state.mockResolvedValue(makeState({ answered: 1, current_question_id: "q2" }));
    fireEvent.change(screen.getByLabelText(/your answer/i), { target: { value: "Second try" } });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));

    expect(await screen.findByText(Q2)).toBeInTheDocument();
    expect(screen.getByText(/already saved, so the page has been refreshed/i)).toBeInTheDocument();
    expect(mocks.state).toHaveBeenCalledWith("i1");
  });

  it("keeps the typed text when saving fails for another reason", async () => {
    await startSession();
    mocks.answer.mockRejectedValue(new Error("network down"));
    fireEvent.change(screen.getByLabelText(/your answer/i), { target: { value: "Keep me" } });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));
    expect(await screen.findByRole("alert")).toHaveTextContent("network down");
    expect(screen.getByLabelText(/your answer/i)).toHaveValue("Keep me");
  });
});

describe("voice controls", () => {
  it("shows the speak button only when voice is on and the browser can listen", async () => {
    mocks.canListen.mockReturnValue(true);
    mocks.start.mockResolvedValue(
      makeState({ voice_enabled: true, voice_consent_at: "2026-12-23T10:00:00Z" }),
    );
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    fireEvent.click(screen.getByLabelText(/use my microphone/i));
    fireEvent.click(screen.getByLabelText(/i agree to voice answers/i));
    fireEvent.click(screen.getByRole("button", { name: /start interview/i }));

    expect(await screen.findByRole("button", { name: /speak my answer/i })).toBeInTheDocument();
    expect(screen.getByText(/no audio is stored by resumeintel/i)).toBeInTheDocument();
  });

  it("explains that voice input is unavailable when the browser cannot listen", async () => {
    mocks.canListen.mockReturnValue(false);
    mocks.start.mockResolvedValue(
      makeState({ voice_enabled: true, voice_consent_at: "2026-12-23T10:00:00Z" }),
    );
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    fireEvent.click(screen.getByLabelText(/use my microphone/i));
    fireEvent.click(screen.getByLabelText(/i agree to voice answers/i));
    fireEvent.click(screen.getByRole("button", { name: /start interview/i }));

    // Wait for the live interview first: the setup form shows a similar message before the start.
    expect(await screen.findByRole("button", { name: /submit answer/i })).toBeInTheDocument();
    expect(
      screen.getByText(/voice input is not available in this browser\. type your answer/i),
    ).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /speak my answer/i })).not.toBeInTheDocument();
  });

  it("reads the question aloud only when speech output exists", async () => {
    mocks.canSpeak.mockReturnValue(true);
    mocks.start.mockResolvedValue(makeState());
    render(<PracticeWorkspace />);
    fireEvent.change(await screen.findByLabelText(/role title/i), { target: { value: "Analyst" } });
    fireEvent.click(screen.getByRole("button", { name: /start interview/i }));
    fireEvent.click(await screen.findByRole("button", { name: /read question aloud/i }));
    expect(mocks.speak).toHaveBeenCalledWith(Q1);
  });
});

describe("restoring, finishing and deleting", () => {
  it("resumes the interview the browser remembers, from the server state", async () => {
    window.localStorage.setItem("resumeintel.practice.session", "i1");
    mocks.state.mockResolvedValue(makeState({ answered: 1, current_question_id: "q2" }));
    render(<PracticeWorkspace />);
    expect(await screen.findByText(Q2)).toBeInTheDocument();
    expect(mocks.state).toHaveBeenCalledWith("i1");
    expect(screen.getByText(/answered 1 of 2/i)).toBeInTheDocument();
  });

  it("opens the report for a stored interview that is already completed", async () => {
    window.localStorage.setItem("resumeintel.practice.session", "i1");
    mocks.state.mockResolvedValue(makeState({ status: "completed" }));
    mocks.feedback.mockResolvedValue(REPORT);
    render(<PracticeWorkspace />);
    expect(await screen.findByRole("heading", { name: /your feedback/i })).toBeInTheDocument();
    expect(
      screen.getByText("I learned Docker over a weekend and shipped the fix."),
    ).toBeInTheDocument();
  });

  it("forgets a stored interview the server no longer has", async () => {
    window.localStorage.setItem("resumeintel.practice.session", "gone");
    mocks.state.mockRejectedValue(
      new ApiError(404, {
        code: "not_found",
        message: "Not found.",
        details: null,
        request_id: null,
      }),
    );
    render(<PracticeWorkspace />);
    expect(await screen.findByLabelText(/role title/i)).toBeInTheDocument();
    expect(window.localStorage.getItem("resumeintel.practice.session")).toBeNull();
  });

  it("finishes the last question, then shows feedback and history", async () => {
    window.localStorage.setItem("resumeintel.practice.session", "i1");
    mocks.state.mockResolvedValue(
      makeState({
        answered: 1,
        current_question_id: "q2",
        questions: [question("q1", 1, Q1, true), question("q2", 2, Q2)],
      }),
    );
    mocks.answer.mockResolvedValue({
      answer_id: "a2",
      feedback: FEEDBACK,
      follow_up_added: false,
      all_answered: true,
      state: makeState({ answered: 2, current_question_id: null }),
    });
    mocks.complete.mockResolvedValue(makeState({ status: "completed" }));
    mocks.feedback.mockResolvedValue(REPORT);
    render(<PracticeWorkspace />);

    fireEvent.change(await screen.findByLabelText(/your answer/i), {
      target: { value: "Last answer" },
    });
    fireEvent.click(screen.getByRole("button", { name: /submit answer/i }));
    fireEvent.click(await screen.findByRole("button", { name: /finish and see feedback/i }));

    expect(mocks.complete).toHaveBeenCalledWith("i1");
    expect(await screen.findByRole("heading", { name: /your feedback/i })).toBeInTheDocument();
  });

  it("deletes the transcript only after a second confirmation and then shows it as deleted", async () => {
    window.localStorage.setItem("resumeintel.practice.session", "i1");
    mocks.state.mockResolvedValue(makeState({ status: "completed" }));
    mocks.feedback.mockResolvedValueOnce(REPORT);
    mocks.deleteTranscript.mockResolvedValue(
      makeState({ status: "completed", transcript_deleted: true, questions: [], total: 0 }),
    );
    mocks.feedback.mockResolvedValueOnce({
      ...REPORT,
      transcript_deleted: true,
      answered: 0,
      items: [],
    });
    render(<PracticeWorkspace />);

    fireEvent.click(await screen.findByRole("button", { name: /^delete transcript$/i }));
    expect(
      screen.getByText(/this interview's answers, feedback and generated questions/i),
    ).toBeInTheDocument();
    expect(mocks.deleteTranscript).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: /yes, delete everything/i }));
    await waitFor(() => expect(mocks.deleteTranscript).toHaveBeenCalledWith("i1"));
    expect(await screen.findByText("Transcript deleted")).toBeInTheDocument();
  });

  it("lists past interviews and opens a report from history", async () => {
    mocks.history.mockResolvedValue({
      ...EMPTY_HISTORY,
      sessions: [
        {
          id: "old",
          role_title: "Older analyst",
          interview_type: "hr",
          difficulty: "easy",
          status: "completed",
          answered: 3,
          average_score: 7.5,
          transcript_deleted: false,
          created_at: "2026-12-20T10:00:00Z",
          completed_at: "2026-12-20T10:30:00Z",
        },
      ],
      analytics: {
        ...EMPTY_HISTORY.analytics,
        completed_count: 1,
        average_score: 7.5,
        trend: [7.5],
      },
    });
    mocks.feedback.mockResolvedValue({ ...REPORT, session_id: "old" });
    render(<PracticeWorkspace />);

    const row = (await screen.findByText("Older analyst")).closest("tr");
    expect(row).not.toBeNull();
    fireEvent.click(within(row as HTMLElement).getByRole("button", { name: /view feedback/i }));
    expect(await screen.findByRole("heading", { name: /your feedback/i })).toBeInTheDocument();
    expect(mocks.feedback).toHaveBeenCalledWith("old");
  });
});

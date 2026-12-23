import { apiRequest } from "@/services/api-client";
import type {
  AnswerResult,
  HistoryResponse,
  PracticeInterviewType,
  PracticeDifficulty,
  PracticeReport,
  PracticeState,
  RecruiterMode,
  RecruiterSimulation,
} from "@/types/interview-practice";

export interface StartPracticeInput {
  role_title?: string;
  interview_type: PracticeInterviewType;
  difficulty: PracticeDifficulty;
  job?: string | null;
  resume_version?: string | null;
  voice?: boolean;
  voice_consent?: boolean;
}

export interface AnswerInput {
  question: string;
  text: string;
  elapsed_seconds?: number | null;
  input_mode?: "text" | "voice";
}

export const interviewPracticeApi = {
  start: (input: StartPracticeInput) =>
    apiRequest<PracticeState>("/interviews/start/", { method: "POST", body: input }),

  state: (id: string) => apiRequest<PracticeState>(`/interviews/${id}/`),

  answer: (id: string, input: AnswerInput) =>
    apiRequest<AnswerResult>(`/interviews/${id}/answer/`, { method: "POST", body: input }),

  complete: (id: string) =>
    apiRequest<PracticeState>(`/interviews/${id}/complete/`, { method: "POST" }),

  feedback: (id: string) => apiRequest<PracticeReport>(`/interviews/${id}/feedback/`),

  deleteTranscript: (id: string) =>
    apiRequest<PracticeState>(`/interviews/${id}/transcript/`, { method: "DELETE" }),

  history: () => apiRequest<HistoryResponse>("/interviews/history/"),
};

export interface RecruiterInput {
  mode: RecruiterMode;
  resume_version: string;
  job?: string | null;
}

export const recruiterApi = {
  list: () => apiRequest<RecruiterSimulation[]>("/recruiter-simulations/"),

  run: (input: RecruiterInput) =>
    apiRequest<RecruiterSimulation>("/recruiter-simulations/", { method: "POST", body: input }),

  remove: (id: string) => apiRequest<null>(`/recruiter-simulations/${id}/`, { method: "DELETE" }),
};

import { apiRequest } from "@/services/api-client";
import type {
  InterviewAnswer,
  InterviewDifficulty,
  InterviewFeedback,
  InterviewQuestion,
  InterviewSession,
  SessionSummary,
} from "@/types/interviews";

export interface SessionInput {
  role_title: string;
  difficulty: InterviewDifficulty;
  job?: string | null;
}

export const interviewsApi = {
  sessions: () => apiRequest<InterviewSession[]>("/interview-sessions/"),

  createSession: (input: SessionInput) =>
    apiRequest<InterviewSession>("/interview-sessions/", { method: "POST", body: input }),

  startSession: (id: string) =>
    apiRequest<InterviewSession>(`/interview-sessions/${id}/start/`, { method: "POST" }),

  completeSession: (id: string) =>
    apiRequest<InterviewSession>(`/interview-sessions/${id}/complete/`, { method: "POST" }),

  generateQuestions: (id: string, count = 8, resumeVersionId?: string) =>
    apiRequest<InterviewQuestion[]>(`/interview-sessions/${id}/generate-questions/`, {
      method: "POST",
      body: { count, resume_version: resumeVersionId ?? null },
    }),

  questions: (sessionId: string) =>
    apiRequest<InterviewQuestion[]>(`/interview-questions/?session=${sessionId}`),

  submitAnswer: (questionId: string, text: string) =>
    apiRequest<InterviewAnswer>("/interview-answers/", {
      method: "POST",
      body: { question: questionId, text },
    }),

  answers: () => apiRequest<InterviewAnswer[]>("/interview-answers/"),

  feedback: () => apiRequest<InterviewFeedback[]>("/interview-feedback/"),

  summary: (id: string) => apiRequest<SessionSummary>(`/interview-sessions/${id}/summary/`),
};

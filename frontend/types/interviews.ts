/** Mock interview types (FR-1001 to FR-1004). They mirror backend/apps/interviews. */

export type InterviewDifficulty = "easy" | "medium" | "hard";
export type InterviewStatus = "planned" | "in_progress" | "completed";

export interface InterviewSession {
  id: string;
  job: string | null;
  role_title: string;
  difficulty: InterviewDifficulty;
  status: InterviewStatus;
  started_at: string | null;
  completed_at: string | null;
  question_count: number;
  created_at: string;
  updated_at: string;
}

export interface InterviewQuestion {
  id: string;
  session: string;
  position: number;
  category: string;
  text: string;
  created_at: string;
}

export interface InterviewAnswer {
  id: string;
  question: string;
  text: string;
  word_count: number;
  created_at: string;
}

export interface InterviewFeedback {
  id: string;
  answer: string;
  score: number;
  strengths: string[];
  improvements: string[];
  breakdown: { dimensions?: Record<string, number>; [key: string]: unknown };
  rubric_version: string;
  created_at: string;
}

export interface SessionSummaryItem {
  position: number;
  category: string;
  question: string;
  answered: boolean;
  score: number | null;
}

export interface SessionSummary {
  session_id: string;
  status: InterviewStatus;
  questions_total: number;
  answered: number;
  unanswered: number;
  average_score: number | null;
  dimensions: Record<string, number>;
  weakest_dimension: string | null;
  next_step: string | null;
  items: SessionSummaryItem[];
  rubric_version: string;
  disclaimer: string;
}

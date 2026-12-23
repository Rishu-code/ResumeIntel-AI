/** Practice interview and recruiter simulation types. They mirror backend/apps/interviews. */

export type PracticeInterviewType =
  "hr" | "technical" | "behavioral" | "project" | "fresher" | "role_specific";

export type PracticeDifficulty = "easy" | "medium" | "hard";
export type PracticeStatus = "planned" | "in_progress" | "completed";

export const INTERVIEW_TYPE_LABEL: Record<PracticeInterviewType, string> = {
  hr: "HR interview",
  technical: "Technical interview",
  behavioral: "Behavioural interview",
  project: "Project-based interview",
  fresher: "Fresher interview",
  role_specific: "Role-specific interview",
};

export const DIMENSION_LABEL: Record<string, string> = {
  relevance: "Relevance",
  technical_coverage: "Technical coverage",
  completeness: "Completeness",
  clarity: "Clarity",
};

export interface PracticeQuestionState {
  id: string;
  position: number;
  category: string;
  text: string;
  skill: string;
  is_follow_up: boolean;
  answered: boolean;
}

/** Full state of one practice interview. Returned on every call, so a reloaded page can resume. */
export interface PracticeState {
  id: string;
  role_title: string;
  interview_type: PracticeInterviewType;
  difficulty: PracticeDifficulty;
  status: PracticeStatus;
  voice_enabled: boolean;
  voice_consent_at: string | null;
  transcript_deleted: boolean;
  time_limit_seconds: number;
  follow_ups_allowed: boolean;
  questions: PracticeQuestionState[];
  answered: number;
  total: number;
  current_question_id: string | null;
  started_at: string | null;
  completed_at: string | null;
}

export interface ConceptCheck {
  skill: string;
  expected: string[];
  mentioned: string[];
  not_mentioned: string[];
  note: string;
}

export interface PracticeFeedback {
  id: string;
  answer: string;
  score: number;
  strengths: string[];
  improvements: string[];
  breakdown: {
    dimensions?: Record<string, number | null>;
    concept_check?: ConceptCheck | null;
    outline?: string[];
    timed_out?: boolean;
    profile?: string;
    [key: string]: unknown;
  };
  rubric_version: string;
  created_at: string;
}

export interface AnswerResult {
  answer_id: string;
  feedback: PracticeFeedback;
  follow_up_added: boolean;
  all_answered: boolean;
  state: PracticeState;
}

export interface ReportItem {
  position: number;
  category: string;
  question: string;
  skill: string;
  is_follow_up: boolean;
  answered: boolean;
  transcript: string | null;
  score: number | null;
  dimensions: Record<string, number | null> | null;
  strengths: string[];
  improvements: string[];
  concept_check: ConceptCheck | null;
  outline: string[] | null;
  timed_out: boolean | null;
}

export interface PracticeReport {
  session_id: string;
  status: PracticeStatus;
  interview_type: PracticeInterviewType;
  difficulty: PracticeDifficulty;
  transcript_deleted: boolean;
  questions_total: number;
  answered: number;
  average_score: number | null;
  dimensions: Record<string, number | null>;
  weakest_dimension: string | null;
  next_step: string | null;
  items: ReportItem[];
  evaluation_version: string;
  disclaimer: string;
}

export interface HistoryRow {
  id: string;
  role_title: string;
  interview_type: PracticeInterviewType;
  difficulty: PracticeDifficulty;
  status: PracticeStatus;
  answered: number;
  average_score: number | null;
  transcript_deleted: boolean;
  created_at: string;
  completed_at: string | null;
}

export interface HistoryResponse {
  sessions: HistoryRow[];
  analytics: {
    completed_count: number;
    average_score: number | null;
    dimensions: Record<string, number | null>;
    trend: number[];
    best_session_id: string | null;
    weakest_session_id: string | null;
  };
  evaluation_version: string;
  disclaimer: string;
}

export type RecruiterMode = "hr" | "technical" | "hiring_manager" | "startup" | "enterprise";

export const RECRUITER_MODE_LABEL: Record<RecruiterMode, string> = {
  hr: "HR recruiter",
  technical: "Technical recruiter",
  hiring_manager: "Hiring manager",
  startup: "Startup recruiter",
  enterprise: "Enterprise recruiter",
};

export interface RecruiterResult {
  mode: RecruiterMode;
  mode_label: string;
  disclaimer: string;
  recruiter_version: string;
  first_impression: string[];
  resume_clarity: { level: "clear" | "mixed" | "unclear"; points: string[] };
  relevant_qualifications: {
    job_used: boolean;
    matched: string[];
    missing_required: string[];
    transferable: { skill: string; via: string[] }[];
    note: string;
  };
  strengths: { text: string; lines: number[] }[];
  potential_concerns: { text: string; lines: number[] }[];
  interview_questions: string[];
  recommended_improvements: string[];
  signals: Record<string, number | null>;
  scope_note: string;
}

export interface RecruiterSimulation {
  id: string;
  mode: RecruiterMode;
  resume_version: string;
  job: string | null;
  result: RecruiterResult;
  rubric_version: string;
  created_at: string;
}

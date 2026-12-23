/** Cover letter types (FR-1101 to FR-1103). They mirror backend/apps/cover_letters. */

export type CoverLetterTone =
  "professional" | "formal" | "concise" | "enthusiastic" | "fresher" | "experienced";
export type CoverLetterStatus = "draft" | "final";
export type CoverLetterOutput = "pdf" | "docx";

export const COVER_LETTER_TONES: readonly CoverLetterTone[] = [
  "professional",
  "formal",
  "concise",
  "enthusiastic",
  "fresher",
  "experienced",
];

export interface CoverLetter {
  id: string;
  title: string;
  job: string | null;
  resume_version: string | null;
  body: string;
  company_info: string;
  tone: CoverLetterTone;
  variant: number;
  status: CoverLetterStatus;
  created_at: string;
  updated_at: string;
}

export interface CoverLetterInput {
  title: string;
  job?: string | null;
  resume_version?: string | null;
  body?: string;
  company_info?: string;
  tone?: CoverLetterTone;
  status?: CoverLetterStatus;
}

export interface CoverLetterDraftRequest {
  tone?: CoverLetterTone;
  company_info?: string;
  /** Omit to move to the next wording. The facts do not change. */
  variant?: number;
}

export interface CoverLetterDraft {
  body: string;
  tone: CoverLetterTone;
  variant: number;
  claims: string[];
  achievements: string[];
  notes: string[];
}

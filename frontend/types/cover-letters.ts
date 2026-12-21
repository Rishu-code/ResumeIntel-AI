/** Cover letter types (FR-1101 to FR-1103). They mirror backend/apps/cover_letters. */

export type CoverLetterTone = "formal" | "friendly" | "confident";
export type CoverLetterStatus = "draft" | "final";

export interface CoverLetter {
  id: string;
  title: string;
  job: string | null;
  resume_version: string | null;
  body: string;
  tone: CoverLetterTone;
  status: CoverLetterStatus;
  created_at: string;
  updated_at: string;
}

export interface CoverLetterInput {
  title: string;
  job?: string | null;
  resume_version?: string | null;
  body?: string;
  tone?: CoverLetterTone;
  status?: CoverLetterStatus;
}

export interface CoverLetterDraft {
  body: string;
  claims: string[];
  notes: string[];
}

import { apiRequest } from "@/services/api-client";

/** Same limit as the backend serializer (20,000 characters). */
export const MAX_RESUME_CHARS = 20000;

export interface FirstScoreIssue {
  category: string;
  severity: string;
  message: string;
}

/** The limited FR-702 result. Evidence, rewrites and history are not included. */
export interface FirstScoreResult {
  version: string;
  overall: number;
  confidence: number;
  issue_count: number;
  top_issues: FirstScoreIssue[];
  locked: string[];
  disclaimer: string;
}

export interface GuestAnalysis {
  id: string;
  status: "queued" | "running" | "completed" | "failed";
  result: Partial<FirstScoreResult> & { error?: string };
  created_at: string;
  expires_at: string;
}

/** Submits resume text for a first score without an account (POST /api/v1/guest/analyses/). */
export function submitFirstScore(resumeText: string): Promise<GuestAnalysis> {
  return apiRequest<GuestAnalysis>("/guest/analyses/", {
    method: "POST",
    body: { resume_text: resumeText },
  });
}

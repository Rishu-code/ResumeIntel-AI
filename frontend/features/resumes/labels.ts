import { authErrorMessage } from "@/lib/auth-messages";
import type { ParseStatus } from "@/types/resumes";
import { ApiError } from "@/types/api";

export const WARNING_LABELS: Record<string, string> = {
  multi_column_layout_detected:
    "Two-column layout detected. Columns were read in order, so check the section order.",
  ocr_used_text_may_contain_errors: "Text was read with OCR and may contain errors.",
  image_only_pages_skipped: "Some pages hold only images and were skipped.",
  no_sections_detected: "No standard section headings were found.",
  "missing_section:experience": "No work experience section was found.",
  "missing_section:education": "No education section was found.",
  "missing_section:skills": "No skills section was found.",
  name_not_found: "No name was found.",
  email_not_found: "No email address was found.",
  phone_not_found: "No phone number was found.",
  invalid_email_format: "An email-like value was found, but it is not a valid address.",
  nlp_model_unavailable_pattern_rules_used:
    "The language model is not installed, so names and places were matched with patterns only.",
};

export function warningLabel(code: string): string {
  return WARNING_LABELS[code] ?? code.replace(/_/g, " ");
}

export const STATUS_LABELS: Record<ParseStatus, string> = {
  queued: "Queued",
  running: "Parsing",
  succeeded: "Parsed",
  failed: "Failed",
};

export type ConfidenceLevel = "high" | "medium" | "low" | "none";

export function confidenceLevel(confidence: number): ConfidenceLevel {
  if (confidence <= 0) return "none";
  if (confidence >= 0.8) return "high";
  if (confidence >= 0.5) return "medium";
  return "low";
}

export const CONFIDENCE_LABELS: Record<ConfidenceLevel, string> = {
  high: "High confidence",
  medium: "Check this",
  low: "Low confidence",
  none: "Not found",
};

/** Error text for resume calls. The backend message is already plain language. */
export function resumeErrorMessage(error: unknown): string {
  if (error instanceof ApiError && error.message) {
    return error.message;
  }
  return authErrorMessage(error);
}

export function isTerminal(status: ParseStatus | undefined): boolean {
  return status === "succeeded" || status === "failed";
}

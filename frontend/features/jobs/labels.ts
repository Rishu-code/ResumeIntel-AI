import type { EvidenceConfidence, RequirementStatus } from "@/types/jobs";

export const STATUS_LABELS: Record<RequirementStatus, string> = {
  met: "Evidence found",
  transferable: "Related evidence",
  missing: "Not found in resume",
  uncertain: "Cannot verify",
};

export const STATUS_TONES: Record<RequirementStatus, "success" | "accent" | "warning" | "neutral"> =
  {
    met: "success",
    transferable: "accent",
    missing: "warning",
    uncertain: "neutral",
  };

export const CONFIDENCE_LABELS: Record<EvidenceConfidence, string> = {
  high: "High",
  medium: "Medium",
  low: "Low",
};

export const COMPONENT_LABELS: Record<string, string> = {
  technical_skills: "Technical skills",
  experience: "Experience",
  education: "Education",
  keywords: "Keyword coverage",
  project_relevance: "Project relevance",
};

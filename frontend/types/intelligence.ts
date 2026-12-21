/**
 * Digital twin (FR-901), evidence checker (FR-902) and resume pipeline types.
 * They mirror backend/apps/analysis (twin_views.py, twin.py, agent_views.py, agent_services.py).
 * Scores are deterministic estimates from fixed rules, not employer ATS results.
 */

export interface TwinLine {
  text: string;
  line: number | null;
}

export interface TwinBullet extends TwinLine {
  metrics?: string[];
}

export interface TwinRole {
  heading: TwinLine | null;
  bullets: TwinBullet[];
}

export interface TwinSkill {
  name: string;
  line: number | null;
}

export interface TwinEducation {
  text: string;
  line: number | null;
  degree_level: string | null;
}

export interface ResumeTwin {
  schema_version: string;
  roles: TwinRole[];
  skills: TwinSkill[];
  education: TwinEducation[];
  certifications: TwinLine[];
}

export interface TwinResponse {
  twin: ResumeTwin;
  version_id: string;
  score: { overall: number; confidence: number };
  disclaimer: string;
}

export type EvidenceElement = string;

export interface EvidenceKnowledge {
  source_id: string;
  chunk_id: string;
}

export interface EvidenceFlag {
  element: EvidenceElement;
  suggestion: string;
  knowledge: EvidenceKnowledge[];
}

export interface EvidenceClaim {
  section: string;
  text: string;
  elements_present: EvidenceElement[];
  elements_missing: EvidenceElement[];
  flags: EvidenceFlag[];
}

export interface EvidenceResponse {
  elements: EvidenceElement[];
  claims: EvidenceClaim[];
  summary: { checked: number; flagged: number; complete: number };
  methodology: { rules: string; evaluation: string };
}

export interface PipelineIssue {
  issue_id: string;
  rule_code: string;
  message: string;
  source_text: string;
}

export interface PipelineSuggestion {
  original: string;
  proposed: string;
  status: "accepted" | "needs_confirmation" | "rejected";
  reasons: string[];
  origin: string;
  issue_ids: string[];
  new_numbers: string[];
  new_skills: string[];
  new_names: string[];
}

export interface PipelineMatch {
  score: number;
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  disclaimer: string;
}

export interface PipelineResponse {
  status: "completed" | "failed";
  errors: string[];
  steps: string[];
  ats: {
    overall: number | null;
    overall_precise: number | null;
    confidence: number | null;
    issues: PipelineIssue[];
  };
  match: PipelineMatch | null;
  suggestions: PipelineSuggestion[];
  rejected: PipelineSuggestion[];
  methodology: Record<string, unknown>;
}

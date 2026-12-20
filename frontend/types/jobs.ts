export type RequirementStatus = "met" | "transferable" | "missing" | "uncertain";
export type EvidenceConfidence = "high" | "medium" | "low";

export interface JobRequirement {
  id: string;
  position: number;
  text: string;
  is_required: boolean;
  skill: string | null;
}

export interface JobDescription {
  id: string;
  title: string;
  company: string;
  source_url: string;
  raw_text: string;
  requirements: JobRequirement[];
  created_at: string;
  updated_at: string;
}

export interface JobDescriptionInput {
  title: string;
  company?: string;
  raw_text: string;
}

export interface EvidenceRow {
  requirement: string;
  kind: string;
  resume_evidence: string;
  source_line: number | null;
  status: RequirementStatus;
  confidence: EvidenceConfidence;
  explanation: string;
  recommended_action: string;
}

export interface ComponentScore {
  score: number | null;
  weight: number;
  applicable: boolean;
}

export interface MatchResult {
  score: number | null;
  confidence: number;
  components: Record<string, ComponentScore>;
  matched_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  missing_certifications: string[];
  transferable_skills: { skill: string; via: string[] }[];
  uncertain_requirements: { requirement: string; reason: string }[];
  matched_terms: string[];
  missing_terms: string[];
  evidence_matrix: EvidenceRow[];
  improvement_suggestions: string[];
  requirements: {
    required_skills: string[];
    preferred_skills: string[];
    min_years: number | null;
    degree_level: string | null;
    certifications: string[];
  };
  methodology: {
    rubric_version: string;
    llm_used: boolean;
    weights: Record<string, number>;
    semantic_similarity: string;
    protected_characteristics: string;
  };
  disclaimer: string;
}

export interface JobMatch {
  id: string;
  job: string;
  resume_version: string;
  status: "queued" | "completed" | "failed";
  score: number | null;
  matched_terms: string[];
  missing_terms: string[];
  rubric_version: string;
  result: Partial<MatchResult>;
  created_at: string;
  updated_at: string;
}

export interface CompareRow {
  job_id: string;
  job_title: string;
  company: string;
  match_id: string;
  score: number | null;
  required_skill_count: number;
  matched_required_skills: string[];
  missing_required_skills: string[];
  missing_preferred_skills: string[];
  experience_alignment: string;
  improvement_opportunities: string[];
  disclaimer: string;
}

export interface CompareResponse {
  rows: CompareRow[];
  count: number;
}

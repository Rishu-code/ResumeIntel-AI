/** Resume optimizer types. They mirror backend/apps/optimizer (views.py, services.py). */

export type OptimizationRunStatus = "completed" | "failed";
export type SuggestionDecision = "pending" | "accepted" | "edited" | "rejected";
export type CriticStatus = "accepted" | "needs_confirmation" | "rejected";

export interface OptimizationSuggestion {
  id: string;
  position: number;
  original: string;
  proposed: string;
  critic_status: CriticStatus;
  critic_reasons: string[];
  issue_ids: string[];
  origin: string;
  decision: SuggestionDecision;
  final_text: string;
  decided_at: string | null;
}

export interface OptimizationRun {
  id: string;
  resume_version_id: string;
  status: OptimizationRunStatus;
  pipeline_version: string;
  methodology: Record<string, unknown>;
  result_version_id: string | null;
  applied_at: string | null;
  created_at: string;
  suggestions?: OptimizationSuggestion[];
}

export interface OptimizationApplyResult {
  version_id: string;
  version_number: number;
  applied_suggestion_ids: string[];
  unmatched_suggestion_ids: string[];
}

export interface OptimizationCompare {
  preview: boolean;
  original_version_id: string;
  optimised_version_id: string | null;
  operations: unknown[];
  counts: Record<string, number>;
  scores: {
    original: { overall: number; confidence: number };
    optimised: { overall: number; confidence: number };
  };
  disclaimer: string;
}

export interface DecisionInput {
  decision: Exclude<SuggestionDecision, "pending">;
  final_text?: string;
  confirm_new_facts?: boolean;
}

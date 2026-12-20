/** Analysis, score, report and dashboard types. They mirror backend/apps/analysis (serializers, views). */

export type IssueSeverity = "critical" | "high" | "medium" | "low" | "passed";

export interface CategoryScoreData {
  score: number | null;
  weight: number;
  earned_points: number;
  possible_points: number;
  rules_total: number;
  rules_evaluated: number;
}

export interface AnalysisIssue {
  id: string;
  issue_id: string;
  severity: IssueSeverity;
  category: string;
  rule_code: string;
  confidence: string;
  message: string;
  explanation: string;
  suggestion: string;
  source_text: string;
  evidence_ref: string;
  /** DRF serialises decimals as strings. */
  score_impact: string;
  section: string | null;
}

export interface AnalysisRecommendation {
  id: string;
  priority: number;
  title: string;
  body: string;
  status: "open" | "accepted" | "rejected";
  issue: string | null;
}

export interface AnalysisScore {
  overall: number;
  category_scores: Record<string, CategoryScoreData>;
  formula_version: string;
  confidence: number;
  methodology: {
    mode?: string;
    not_evaluated?: string[];
    disclaimer?: string;
    llm_used?: boolean;
    confidence_band?: string;
  };
}

export interface Analysis {
  id: string;
  resume_version: string;
  target_job: string | null;
  status: "queued" | "running" | "completed" | "failed";
  engine_version: string;
  error_code: string;
  completed_at: string | null;
  score: AnalysisScore | null;
  issues: AnalysisIssue[];
  recommendations: AnalysisRecommendation[];
  created_at: string;
}

export interface ResumeReport {
  id: string;
  analysis_id: string;
  size_bytes: number;
  sha256: string;
  rubric_version: string;
  created_at: string;
  download_url: string;
}

export interface DashboardOverview {
  resume_count: number;
  analysis_count: number;
  report_count: number;
  scored_resume_count: number;
  average_overall: number | null;
  open_critical_high_issues: number;
  resumes: {
    resume_id: string;
    title: string;
    overall: number;
    confidence: number;
    analyzed_at: string;
  }[];
  recent_analyses: {
    analysis_id: string;
    resume_id: string;
    title: string;
    overall: number;
    created_at: string;
  }[];
}

export interface DashboardAnalytics {
  score_history: {
    analysis_id: string;
    resume_id: string;
    title: string;
    created_at: string;
    overall: number;
    confidence: number;
  }[];
  activity_by_day: { date: string; analyses: number }[];
  category_averages: Record<string, number>;
  severity_distribution: Record<"critical" | "high" | "medium" | "low", number>;
}

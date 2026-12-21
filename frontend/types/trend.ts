/** Score trend (FR-601). Mirrors backend/apps/analysis/trend.py and trend_views.py. */

export interface TrendPoint {
  version_id: string;
  version_number: number;
  created_at: string;
  source: string;
  analysis_id: string | null;
  overall: number | null;
  confidence: number | null;
  formula_version: string;
}

export interface TrendResponse {
  resume_id: string;
  limit: number;
  points: TrendPoint[];
  disclaimer: string;
}

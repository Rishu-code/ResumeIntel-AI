/** Learning plan types (Phase 17). Mirror backend/apps/career/plan_views.py and learning_plan.py. */

export const PLAN_DURATIONS = [30, 60, 90, 180] as const;
export type PlanDuration = (typeof PLAN_DURATIONS)[number];

export const EXPERIENCE_LEVELS = ["student", "junior", "mid", "senior"] as const;
export type ExperienceLevel = (typeof EXPERIENCE_LEVELS)[number];

export const LEARNING_STYLES = ["reading", "video", "hands_on", "project"] as const;
export type LearningStyle = (typeof LEARNING_STYLES)[number];

export interface LearningPlanRequest {
  job_match: string;
  duration_days: PlanDuration;
  study_hours_per_week: number;
  experience_level: ExperienceLevel;
  learning_style: LearningStyle;
  existing_skills: string[];
  target_role?: string;
}

export interface SkillAnalysis {
  existing_skills: string[];
  missing_mandatory_skills: string[];
  missing_preferred_skills: string[];
  transferable_skills: string[];
  skills_requiring_improvement: string[];
  supporting_skills: string[];
  transferable_via: Record<string, string[]>;
}

export interface RadarPoint {
  skill: string;
  level: number;
}

export interface DependencyEdge {
  from: string;
  to: string;
}

export interface PrerequisiteStatus {
  skill: string;
  status: "already_have" | "learn_first";
}

export interface LearningItem {
  skill: string;
  kind: "required" | "preferred" | "prerequisite";
  estimated_hours: number;
  prerequisites: PrerequisiteStatus[];
  learning_resources: string[];
  resources_note: string | null;
  exercises: string[];
  assessment: string;
  interview_prep: string;
}

export interface WeekProjectRef {
  id: string;
  title: string;
}

export interface PlanWeek {
  week: number;
  estimated_hours: number;
  objective: string;
  learning_items: LearningItem[];
  portfolio_projects: WeekProjectRef[];
  milestones: string[];
}

export interface PlanBeyond {
  skill: string;
  estimated_hours_left: number;
}

export interface LearningPlan {
  duration_days: PlanDuration;
  weeks: PlanWeek[];
  beyond_plan: PlanBeyond[];
  unattached_projects: WeekProjectRef[];
  estimate_note: string;
}

export interface ProjectRecommendation {
  id: string;
  title: string;
  problem_statement: string;
  technology_stack: string[];
  required_skills: string[];
  covers_missing_skills: string[];
  already_have_skills: string[];
  features: string[];
  development_milestones: string[];
  expected_learning_outcomes: string[];
  estimated_weeks: string;
  match_count: number;
}

export interface LearningPlanResponse {
  job_match: string;
  target_role: string;
  config: Omit<LearningPlanRequest, "job_match" | "existing_skills" | "target_role">;
  analysis: SkillAnalysis;
  radar: RadarPoint[];
  dependency_graph: { nodes: string[]; edges: DependencyEdge[] };
  plan: LearningPlan;
  projects: ProjectRecommendation[];
  disclaimer: string;
}

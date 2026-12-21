/** Career intelligence types (FR-602, FR-904). They mirror backend/apps/career. */

export type WorkMode = "remote" | "hybrid" | "onsite" | "any";
export type RoadmapStatus = "draft" | "active" | "archived";
export type MilestoneStatus = "pending" | "in_progress" | "done";

export interface CareerProfile {
  current_title: string;
  years_experience: number | null;
  target_roles: string[];
  preferred_locations: string[];
  work_mode: WorkMode;
  updated_at: string;
}

export interface CareerRoadmap {
  id: string;
  title: string;
  target_role: string;
  status: RoadmapStatus;
  target_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface RoadmapMilestone {
  id: string;
  roadmap: string;
  title: string;
  description: string;
  position: number;
  status: MilestoneStatus;
  due_date: string | null;
  skill: number | null;
  created_at: string;
  updated_at: string;
}

export interface ImprovementGoal {
  id: string;
  resume: string;
  target_role: string;
  target_score: number | null;
  job: string | null;
  created_at: string;
  updated_at: string;
}

export interface GoalProgressCycle {
  position: number;
  version_id: string;
  version_number: number;
  overall_score: number | null;
  match_score: number | null;
}

export interface GoalProgress {
  goal_id: string;
  target_score: number | null;
  cycles_recorded: number;
  cycles_needed: number;
  cycles: GoalProgressCycle[];
  status: "in_progress" | "target_reached";
  summary: GoalProgressSummary | null;
}

export interface GoalProgressSummary {
  overall_before: number | null;
  overall_after: number | null;
  overall_change: number | null;
  categories: {
    category: string;
    before: number | null;
    after: number | null;
    change: number | null;
  }[];
  compared_versions: string[];
  next_action: string;
}

export interface RoadmapGenerateResult {
  roadmap_id: string;
  job_match_id: string;
  created: number;
  skipped: number;
}

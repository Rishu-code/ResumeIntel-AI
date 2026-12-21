import { apiRequest } from "@/services/api-client";
import type {
  CareerProfile,
  CareerRoadmap,
  GoalProgress,
  ImprovementGoal,
  MilestoneStatus,
  RoadmapGenerateResult,
  RoadmapMilestone,
  RoadmapStatus,
} from "@/types/career";

export interface RoadmapInput {
  title: string;
  target_role: string;
  status?: RoadmapStatus;
  target_date?: string | null;
}

export interface GoalInput {
  resume: string;
  target_role: string;
  target_score?: number | null;
  job?: string | null;
}

export interface MilestoneInput {
  roadmap: string;
  title: string;
  description?: string;
  status?: MilestoneStatus;
}

export const careerApi = {
  profile: () => apiRequest<CareerProfile>("/career/profile/"),

  updateProfile: (input: Partial<CareerProfile>) =>
    apiRequest<CareerProfile>("/career/profile/", { method: "PATCH", body: input }),

  roadmaps: () => apiRequest<CareerRoadmap[]>("/career/roadmaps/"),

  createRoadmap: (input: RoadmapInput) =>
    apiRequest<CareerRoadmap>("/career/roadmaps/", { method: "POST", body: input }),

  milestones: (roadmapId: string) =>
    apiRequest<RoadmapMilestone[]>(`/career/milestones/?roadmap=${roadmapId}`),

  createMilestone: (input: MilestoneInput) =>
    apiRequest<RoadmapMilestone>("/career/milestones/", { method: "POST", body: input }),

  setMilestoneStatus: (id: string, status: MilestoneStatus) =>
    apiRequest<RoadmapMilestone>(`/career/milestones/${id}/`, {
      method: "PATCH",
      body: { status },
    }),

  generateSteps: (roadmapId: string, jobMatchId: string) =>
    apiRequest<RoadmapGenerateResult>(`/career/roadmaps/${roadmapId}/generate/`, {
      method: "POST",
      body: { job_match: jobMatchId },
    }),

  goals: () => apiRequest<ImprovementGoal[]>("/career/goals/"),

  createGoal: (input: GoalInput) =>
    apiRequest<ImprovementGoal>("/career/goals/", { method: "POST", body: input }),

  recordCycle: (goalId: string, resumeVersionId: string) =>
    apiRequest<unknown>(`/career/goals/${goalId}/cycles/`, {
      method: "POST",
      body: { resume_version: resumeVersionId },
    }),

  goalProgress: (goalId: string) => apiRequest<GoalProgress>(`/career/goals/${goalId}/progress/`),
};

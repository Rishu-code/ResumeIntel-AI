import { apiRequest } from "@/services/api-client";
import type { LearningPlanRequest, LearningPlanResponse } from "@/types/learning-plan";

export const learningPlanApi = {
  build: (input: LearningPlanRequest) =>
    apiRequest<LearningPlanResponse>("/career/learning-plans/", { method: "POST", body: input }),
};

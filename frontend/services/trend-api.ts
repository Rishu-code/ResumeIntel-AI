import { apiRequest } from "@/services/api-client";
import type { TrendResponse } from "@/types/trend";

export const trendApi = {
  trend: (resumeId: string) => apiRequest<TrendResponse>(`/resumes/${resumeId}/trend/`),
};

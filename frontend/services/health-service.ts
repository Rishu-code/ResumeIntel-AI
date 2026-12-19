import { apiRequest } from "@/services/api-client";
import type { LivenessResponse, ReadinessResponse } from "@/types/api";

export const healthService = {
  /** Process is up. Does not touch dependencies. */
  live: () => apiRequest<LivenessResponse>("/health/live/"),
  /** Dependencies (PostgreSQL, Redis) are reachable. */
  ready: () => apiRequest<ReadinessResponse>("/health/ready/"),
};

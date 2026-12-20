import { apiRequest } from "@/services/api-client";
import type { CompareResponse, JobDescription, JobDescriptionInput, JobMatch } from "@/types/jobs";

export const jobsApi = {
  list: () => apiRequest<JobDescription[]>("/jobs/"),

  get: (id: string) => apiRequest<JobDescription>(`/jobs/${id}/`),

  create: (input: JobDescriptionInput) =>
    apiRequest<JobDescription>("/jobs/", { method: "POST", body: input }),

  remove: (id: string) => apiRequest<null>(`/jobs/${id}/`, { method: "DELETE" }),

  match: (jobId: string, resumeVersionId: string) =>
    apiRequest<JobMatch>("/jobs/match/", {
      method: "POST",
      body: { job: jobId, resume_version: resumeVersionId },
    }),

  matches: () => apiRequest<JobMatch[]>("/jobs/matches/"),

  matchDetail: (id: string) => apiRequest<JobMatch>(`/jobs/matches/${id}/`),

  compare: (jobIds: string[], resumeVersionId: string) =>
    apiRequest<CompareResponse>("/jobs/compare/", {
      method: "POST",
      body: { job_ids: jobIds, resume_version: resumeVersionId },
    }),
};

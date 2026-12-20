import { apiBaseUrl, apiRequest } from "@/services/api-client";
import type {
  Analysis,
  CompareResponse,
  DashboardAnalytics,
  DashboardOverview,
  HeatmapResponse,
  IssueSeverity,
  ResumeReport,
} from "@/types/analysis";

export interface IssueFilters {
  severity?: IssueSeverity;
  category?: string;
}

export const analysisApi = {
  analyze: (resumeId: string, targetJob?: string) =>
    apiRequest<Analysis>(`/resumes/${resumeId}/analyze/`, {
      method: "POST",
      body: targetJob ? { target_job: targetJob } : {},
    }),

  analysis: (resumeId: string) => apiRequest<Analysis>(`/resumes/${resumeId}/analysis/`),

  issues: (resumeId: string, filters: IssueFilters = {}) => {
    const query = new URLSearchParams();
    if (filters.severity) query.set("severity", filters.severity);
    if (filters.category) query.set("category", filters.category);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<Analysis["issues"]>(`/resumes/${resumeId}/issues/${suffix}`);
  },

  reports: (resumeId: string) => apiRequest<ResumeReport[]>(`/resumes/${resumeId}/reports/`),

  createReport: (resumeId: string) =>
    apiRequest<ResumeReport>(`/resumes/${resumeId}/reports/`, { method: "POST", body: {} }),

  heatmap: (resumeId: string, versionId?: string) =>
    apiRequest<HeatmapResponse>(
      `/resumes/${resumeId}/heatmap/${versionId ? `?version=${encodeURIComponent(versionId)}` : ""}`,
    ),

  compare: (resumeId: string, from?: string, to?: string) => {
    const query = new URLSearchParams();
    if (from) query.set("from", from);
    if (to) query.set("to", to);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return apiRequest<CompareResponse>(`/resumes/${resumeId}/compare/${suffix}`);
  },

  overview: () => apiRequest<DashboardOverview>("/dashboard/overview/"),

  analytics: () => apiRequest<DashboardAnalytics>("/dashboard/analytics/"),
};

/** Downloads are plain navigations so the browser sends the session cookie and saves the file. */
export function reportDownloadUrl(reportId: string): string {
  return `${apiBaseUrl()}/reports/${reportId}/download/`;
}

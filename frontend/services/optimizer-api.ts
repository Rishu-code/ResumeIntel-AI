import { apiBaseUrl, apiRequest } from "@/services/api-client";
import type {
  DecisionInput,
  OptimizationApplyResult,
  OptimizationCompare,
  OptimizationRun,
  OptimizationSuggestion,
} from "@/types/optimizer";

export const optimizerApi = {
  runs: () => apiRequest<OptimizationRun[]>("/optimizations/"),

  run: (id: string) => apiRequest<OptimizationRun>(`/optimizations/${id}/`),

  createRun: (resumeVersionId: string, targetJobId?: string) =>
    apiRequest<OptimizationRun>("/optimizations/", {
      method: "POST",
      body: {
        resume_version: resumeVersionId,
        target_job: targetJobId ?? null,
        use_llm: false,
      },
    }),

  decide: (suggestionId: string, input: DecisionInput) =>
    apiRequest<OptimizationSuggestion>(`/optimizations/suggestions/${suggestionId}/`, {
      method: "PATCH",
      body: input,
    }),

  apply: (runId: string) =>
    apiRequest<OptimizationApplyResult>(`/optimizations/${runId}/apply/`, { method: "POST" }),

  compare: (runId: string) => apiRequest<OptimizationCompare>(`/optimizations/${runId}/compare/`),
};

/** Export is a plain navigation so the browser sends the session cookie and saves the file. */
export function versionExportUrl(versionId: string, format: "txt" | "docx"): string {
  return `${apiBaseUrl()}/resume-versions/${versionId}/export/?file_format=${format}`;
}

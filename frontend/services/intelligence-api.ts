import { apiRequest } from "@/services/api-client";
import type { EvidenceResponse, PipelineResponse, TwinResponse } from "@/types/intelligence";

export const intelligenceApi = {
  twin: (resumeId: string) => apiRequest<TwinResponse>(`/resumes/${resumeId}/twin/`),

  evidence: (resumeId: string) => apiRequest<EvidenceResponse>(`/resumes/${resumeId}/evidence/`),

  runPipeline: (resumeId: string, targetJobId?: string) =>
    apiRequest<PipelineResponse>(`/resumes/${resumeId}/agent-pipeline/`, {
      method: "POST",
      body: { target_job: targetJobId ?? null, use_llm: false },
    }),
};

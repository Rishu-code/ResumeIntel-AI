import { apiDownload, apiRequest } from "@/services/api-client";
import type {
  CoverLetter,
  CoverLetterDraft,
  CoverLetterDraftRequest,
  CoverLetterInput,
  CoverLetterOutput,
} from "@/types/cover-letters";

export const coverLettersApi = {
  list: () => apiRequest<CoverLetter[]>("/cover-letters/"),

  get: (id: string) => apiRequest<CoverLetter>(`/cover-letters/${id}/`),

  create: (input: CoverLetterInput) =>
    apiRequest<CoverLetter>("/cover-letters/", { method: "POST", body: input }),

  update: (id: string, input: Partial<CoverLetterInput>) =>
    apiRequest<CoverLetter>(`/cover-letters/${id}/`, { method: "PATCH", body: input }),

  remove: (id: string) => apiRequest<null>(`/cover-letters/${id}/`, { method: "DELETE" }),

  /** Writes or rewrites the body. Without a variant, the next wording is used. */
  draft: (id: string, input: CoverLetterDraftRequest = {}) =>
    apiRequest<CoverLetterDraft>(`/cover-letters/${id}/draft/`, { method: "POST", body: input }),

  download: (id: string, output: CoverLetterOutput, title: string) =>
    apiDownload(
      `/cover-letters/${id}/export/?output=${output}`,
      `${title.trim() || "cover-letter"}.${output}`,
    ),
};

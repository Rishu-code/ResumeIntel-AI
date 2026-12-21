import { apiRequest } from "@/services/api-client";
import type { CoverLetter, CoverLetterDraft, CoverLetterInput } from "@/types/cover-letters";

export const coverLettersApi = {
  list: () => apiRequest<CoverLetter[]>("/cover-letters/"),

  get: (id: string) => apiRequest<CoverLetter>(`/cover-letters/${id}/`),

  create: (input: CoverLetterInput) =>
    apiRequest<CoverLetter>("/cover-letters/", { method: "POST", body: input }),

  update: (id: string, input: Partial<CoverLetterInput>) =>
    apiRequest<CoverLetter>(`/cover-letters/${id}/`, { method: "PATCH", body: input }),

  remove: (id: string) => apiRequest<null>(`/cover-letters/${id}/`, { method: "DELETE" }),

  draft: (id: string) =>
    apiRequest<CoverLetterDraft>(`/cover-letters/${id}/draft/`, { method: "POST", body: {} }),
};

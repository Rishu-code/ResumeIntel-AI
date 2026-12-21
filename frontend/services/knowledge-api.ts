import { apiRequest } from "@/services/api-client";
import type { KnowledgeHit, KnowledgeSource } from "@/types/knowledge";

export const knowledgeApi = {
  sources: () => apiRequest<KnowledgeSource[]>("/knowledge/sources/"),

  search: (query: string, limit = 3) =>
    apiRequest<KnowledgeHit[]>(`/knowledge/search/?q=${encodeURIComponent(query)}&limit=${limit}`),
};

import { apiRequest } from "@/services/api-client";
import type { GitHubAnalysis, GitHubAnalysisInput } from "@/types/github";

export const githubApi = {
  list: () => apiRequest<GitHubAnalysis[]>("/github-analyses/"),

  create: (input: GitHubAnalysisInput) =>
    apiRequest<GitHubAnalysis>("/github-analyses/", { method: "POST", body: input }),
};

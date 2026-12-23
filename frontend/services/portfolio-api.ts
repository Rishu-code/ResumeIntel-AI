import { apiRequest } from "@/services/api-client";
import type { PortfolioAnalysis } from "@/types/portfolio";

export const portfolioApi = {
  list: () => apiRequest<PortfolioAnalysis[]>("/portfolio-analyses/"),

  /** Runs the checks now and returns the stored result. Refused addresses come back as failed. */
  create: (url: string) =>
    apiRequest<PortfolioAnalysis>("/portfolio-analyses/", { method: "POST", body: { url } }),
};

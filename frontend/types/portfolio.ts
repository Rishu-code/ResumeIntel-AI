/** Portfolio website analysis (Phase 19). Mirrors backend/apps/portfolio. No score is given. */

export type CheckStatus = "pass" | "warn" | "fail" | "info";
export type RecommendationPriority = "high" | "medium" | "low";
export type PortfolioStatus = "queued" | "completed" | "failed";

export interface PortfolioCheck {
  id: string;
  category: string;
  status: CheckStatus;
  title: string;
  detail: string;
}

export interface PortfolioRecommendation {
  check: string;
  priority: RecommendationPriority;
  action: string;
}

export interface PortfolioReport {
  limits: string;
  summary: Record<CheckStatus, number>;
  recommendations: PortfolioRecommendation[];
  contact_channels: string[];
  broken_links: string[];
  project_sections: number;
  redirects: string[];
  robots: string;
}

export interface PortfolioAnalysis {
  id: string;
  url: string;
  final_url: string;
  status: PortfolioStatus;
  failure_reason: string;
  findings: PortfolioCheck[];
  report: Partial<PortfolioReport>;
  created_at: string;
}

export const PORTFOLIO_CATEGORY_LABEL: Record<string, string> = {
  structure: "Structure and navigation",
  projects: "Project presentation",
  contact: "Contact",
  accessibility: "Accessibility (static checks)",
  mobile: "Mobile",
  metadata: "Metadata",
  technical_seo: "Technical SEO",
  links: "Links",
};

/** Plain-language reasons for a refused or failed analysis. */
export const PORTFOLIO_FAILURE_MESSAGE: Record<string, string> = {
  invalid_url: "That address is not a valid web address. Enter a full http or https address.",
  unsafe_address:
    "That address points at a private or local network, so it cannot be checked. Use the public address of the portfolio.",
  fetch_failed: "The site could not be reached. Check the address and try again later.",
  too_large:
    "The page is larger than the analyzer reads. Check a smaller page, such as the home page.",
  not_html: "That address does not return a web page.",
  page_error: "The page returned an error, so it was not analysed.",
  too_many_redirects: "The site redirects too many times.",
  robots_unavailable:
    "The site's robots.txt could not be read, so the page was not fetched. The analyzer does not fetch pages it cannot check against robots.txt.",
  robots_restricted: "The site restricts automated access, so the page was not fetched.",
  disallowed_by_robots: "The site's robots.txt does not allow this page to be checked.",
};

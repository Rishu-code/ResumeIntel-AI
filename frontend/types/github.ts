/** GitHub profile analysis (Phase 19). Mirrors backend/apps/github_analysis. No score is given. */

import type { ProjectRecommendation } from "@/types/learning-plan";

export type GitHubStatus = "queued" | "completed" | "failed";
export type GitHubPriority = "high" | "medium" | "low";

export interface GitHubRepository {
  name: string;
  url: string;
  language: string;
  description: string;
  readme: {
    present: boolean;
    words: number;
    missing_sections: string[];
    issues: string[];
  };
  structure: Record<string, boolean | number>;
  testing: Record<string, boolean>;
  deployment: { deploy_files: string[]; deploy_workflow: boolean; has_homepage: boolean };
}

export interface GitHubEvidence {
  skill: string;
  resume_lines: number[];
  repo: string;
  url: string;
  source: string;
}

export interface GitHubReport {
  username: string;
  disclaimer: string;
  limits: string;
  not_measured: string;
  api: {
    calls: number;
    rate_limit_remaining: number | null;
    partial: boolean;
    partial_reason: string;
  };
  repos_listed: number;
  forks_skipped: number;
  repos_analysed: number;
  repos_not_analysed: number;
  repositories: GitHubRepository[];
  profile_improvements: { priority: GitHubPriority; action: string }[];
  repository_recommendations: { repo: string; priority: GitHubPriority; action: string }[];
  readme_suggestions: { repo: string; suggestions: string[] }[];
  portfolio_ideas: ProjectRecommendation[];
  consistency: {
    confirmed: string[];
    resume_not_visible: string[];
    repo_not_in_resume: { skill: string; repos: { repo: string; url: string; source: string }[] }[];
    target_not_visible: string[];
  };
  resume_evidence: GitHubEvidence[];
  message?: string;
}

export interface GitHubAnalysis {
  id: string;
  username: string;
  status: GitHubStatus;
  failure_reason: string;
  findings: GitHubReport["profile_improvements"];
  report: Partial<GitHubReport>;
  consent_given_at: string;
  created_at: string;
}

export interface GitHubAnalysisInput {
  username: string;
  consent: true;
  job?: string | null;
  resume_version?: string | null;
}

export const GITHUB_FAILURE_MESSAGE: Record<string, string> = {
  user_not_found: "No GitHub user has that name.",
  not_a_user_account: "Enter a personal GitHub account, not an organization.",
  rate_limited: "The GitHub rate limit was reached. Try again later.",
  unavailable: "GitHub could not be reached. Try again later.",
};

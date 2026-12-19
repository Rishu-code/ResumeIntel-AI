import { env } from "@/lib/env";

/** Single source of truth for site identity and navigation. */
export const site = {
  name: env.NEXT_PUBLIC_APP_NAME,
  url: env.NEXT_PUBLIC_SITE_URL.replace(/\/+$/, ""),
  tagline: "Analyze. Optimize. Upskill. Get Hired.",
  description:
    "ResumeIntel AI analyzes your resume, shows how it reads to applicant tracking systems, and helps you match it to the roles you want.",
  locale: "en_US",
} as const;

export interface NavLink {
  label: string;
  href: string;
  description?: string;
}

export interface NavGroup {
  label: string;
  links: NavLink[];
}

/** Product mega menu. Only pages that exist in this build are linked. */
export const toolGroups: NavGroup[] = [
  {
    label: "Analyze",
    links: [
      {
        label: "Resume Analyzer",
        href: "/resume-analyzer",
        description: "Structured review of your resume",
      },
      {
        label: "ATS Resume Checker",
        href: "/ats-resume-checker",
        description: "ATS-style formatting checks",
      },
      {
        label: "Resume Score Checker",
        href: "/resume-score-checker",
        description: "Score with category breakdown",
      },
    ],
  },
  {
    label: "Match & grow",
    links: [
      {
        label: "Job Description Matcher",
        href: "/job-description-matcher",
        description: "Compare your resume to a job",
      },
      {
        label: "Skill Gap Analyzer",
        href: "/skill-gap-analyzer",
        description: "Find what to learn next",
      },
      {
        label: "Interview Question Generator",
        href: "/interview-question-generator",
        description: "Practice questions by role",
      },
    ],
  },
  {
    label: "Create",
    links: [
      {
        label: "Resume Builder",
        href: "/resume-builder",
        description: "Build from your analysis",
      },
      {
        label: "Resume Templates",
        href: "/resume-templates",
        description: "Layouts for common roles",
      },
      {
        label: "Cover Letter Generator",
        href: "/cover-letter-generator",
        description: "Draft a letter for a role",
      },
    ],
  },
  {
    label: "Portfolio",
    links: [
      {
        label: "GitHub Profile Analyzer",
        href: "/github-profile-analyzer",
        description: "Check profile against your resume",
      },
      {
        label: "Portfolio Analyzer",
        href: "/portfolio-analyzer",
        description: "Review a project portfolio",
      },
    ],
  },
];

export const primaryNav: NavLink[] = [
  { label: "Features", href: "/features" },
  { label: "Pricing", href: "/pricing" },
  { label: "Resume Examples", href: "/resume-examples" },
  { label: "Blog", href: "/blog" },
  { label: "About", href: "/about" },
];

export const footerNav: NavGroup[] = [
  {
    label: "Product",
    links: [
      { label: "Features", href: "/features" },
      { label: "Pricing", href: "/pricing" },
      { label: "Resume Analyzer", href: "/resume-analyzer" },
      { label: "Resume Builder", href: "/resume-builder" },
    ],
  },
  {
    label: "Resources",
    links: [
      { label: "Resume Examples", href: "/resume-examples" },
      { label: "Resume Templates", href: "/resume-templates" },
      { label: "Blog", href: "/blog" },
      { label: "ATS Resume Checker", href: "/ats-resume-checker" },
    ],
  },
  {
    label: "Company",
    links: [
      { label: "About", href: "/about" },
      { label: "Contact", href: "/contact" },
    ],
  },
  {
    label: "Legal",
    links: [
      { label: "Privacy policy", href: "/privacy-policy" },
      { label: "Terms and conditions", href: "/terms-and-conditions" },
    ],
  },
];

/**
 * Copy and configuration for the content and tool pages served by /[slug].
 *
 * Status rules (keep these honest):
 * - "live": the page itself works. Tools that analyse a resume are NOT live yet, because the
 *   analysis service is not built. Those pages say so and offer the upload preview only.
 * - "planned": the feature is described but not built.
 */

export type PageStatus = "live" | "planned";

export interface ContentSection {
  heading: string;
  body: string;
  bullets?: string[];
}

export interface PageDefinition {
  slug: string;
  kind: "content" | "tool" | "examples" | "templates" | "blog" | "legal" | "features" | "about";
  title: string;
  description: string;
  h1: string;
  lead: string;
  status: PageStatus;
  statusNote: string;
  sections: ContentSection[];
}

const notConnected =
  "The analysis engine is not connected yet. The upload below validates your file only. No score is generated.";

export const pages: PageDefinition[] = [
  {
    slug: "about",
    kind: "about",
    title: "About",
    description:
      "What ResumeIntel AI is building, how it approaches resume analysis, and what is live today.",
    h1: "About ResumeIntel AI",
    lead: "We are building tools that explain how a resume reads to people and to applicant tracking systems, so job seekers can see what to change.",
    status: "live",
    statusNote: "This page describes the product as it is planned and currently built.",
    sections: [
      {
        heading: "What we believe",
        body: "A score on its own does not help. A useful review points to the exact line that caused a problem and explains why it matters.",
        bullets: [
          "Every check should link to the text it refers to.",
          "Suggestions should never invent metrics, employers or tools.",
          "Scores are indicators, not guarantees of interviews or offers.",
        ],
      },
      {
        heading: "How we work",
        body: "We publish what is live and what is planned. Demo data on this site is always labelled as synthetic. We do not publish user counts, reviews or partner logos until they are verified.",
      },
    ],
  },
  {
    slug: "features",
    kind: "features",
    title: "Features",
    description:
      "Resume analysis, ATS-style checks, job matching and career tools. Each feature is marked live or planned.",
    h1: "Features",
    lead: "Each feature is marked live or planned. Nothing is presented as available before it works.",
    status: "live",
    statusNote: "Live: the navigation, upload preview and demos. Planned: all analysis engines.",
    sections: [
      {
        heading: "Resume analysis (planned)",
        body: "Section-by-section review with an explanation for each finding and the evidence line it refers to.",
      },
      {
        heading: "ATS-style checks (planned)",
        body: "Formatting and parsing checks that flag common problems. These are not a replica of any specific ATS.",
      },
      {
        heading: "Job description matching (planned)",
        body: "Compares your resume with a job description and lists matched and missing terms.",
      },
      {
        heading: "Skill gap and learning path (planned)",
        body: "Shows skills missing for a target role and suggests what to learn next.",
      },
      {
        heading: "Resume builder and templates (planned)",
        body: "Creates a resume from your confirmed facts. It will never add experience you do not have.",
      },
      {
        heading: "Roadmap",
        body: "Order of work: the analysis engine first, then job matching, then the builder. Dates are not committed yet.",
      },
    ],
  },
  {
    slug: "resume-analyzer",
    kind: "tool",
    title: "Resume Analyzer",
    description:
      "Upload a PDF or DOCX resume to see a structured review. Analysis is in development.",
    h1: "Resume Analyzer",
    lead: "A structured review of your resume with an explanation for each finding.",
    status: "planned",
    statusNote: notConnected,
    sections: [
      {
        heading: "What the review will cover",
        body: "Structure, clarity, impact and keywords, each with the line it refers to.",
      },
    ],
  },
  {
    slug: "ats-resume-checker",
    kind: "tool",
    title: "ATS Resume Checker",
    description:
      "ATS-style formatting and parsing checks for your resume. The checker is in development.",
    h1: "ATS Resume Checker",
    lead: "Checks for formatting and parsing issues that commonly affect how applicant tracking systems read a resume.",
    status: "planned",
    statusNote: notConnected,
    sections: [
      {
        heading: "What is checked",
        body: "Contact block, standard headings, date format, file type and layout issues that can break parsing.",
        bullets: [
          "ATS systems vary. These checks are general guidance, not a certification.",
          "A passing check does not guarantee that a recruiter will read your resume.",
        ],
      },
    ],
  },
  {
    slug: "resume-score-checker",
    kind: "tool",
    title: "Resume Score Checker",
    description: "A 0–100 resume score with a category breakdown. Scoring is in development.",
    h1: "Resume Score Checker",
    lead: "A score with a breakdown by category, so you can see which area to improve first.",
    status: "planned",
    statusNote: notConnected,
    sections: [
      {
        heading: "How scores will be explained",
        body: "Each category score lists the checks behind it. The formula is published and versioned.",
      },
    ],
  },
  {
    slug: "job-description-matcher",
    kind: "tool",
    title: "Job Description Matcher",
    description: "Compare your resume with a job description and see matched and missing terms.",
    h1: "Job Description Matcher",
    lead: "Paste a job description and see which required terms appear in your resume and which are missing.",
    status: "planned",
    statusNote: notConnected,
    sections: [
      {
        heading: "Matching method",
        body: "Keyword matching first, then meaning-based matching. Every missing term links to where it appears in the job text.",
      },
    ],
  },
  {
    slug: "skill-gap-analyzer",
    kind: "tool",
    title: "Skill Gap Analyzer",
    description: "Find skills missing for a target role and the order to learn them.",
    h1: "Skill Gap Analyzer",
    lead: "Compares the skills in your resume with a target role and suggests what to learn first.",
    status: "planned",
    statusNote: notConnected,
    sections: [
      {
        heading: "Output",
        body: "Skills grouped as evidenced, partly evidenced and missing, with suggested learning steps.",
      },
    ],
  },
  {
    slug: "resume-builder",
    kind: "tool",
    title: "Resume Builder",
    description: "Build a resume from facts you confirm. It never adds experience you do not have.",
    h1: "Resume Builder",
    lead: "Start from your own facts. You confirm each line before it appears in the resume.",
    status: "planned",
    statusNote: "The builder is planned. It is not available yet.",
    sections: [
      {
        heading: "Principle",
        body: "The builder shows you each suggested line and asks you to confirm or edit it. Numbers and tools are never added without your input.",
      },
    ],
  },
  {
    slug: "resume-examples",
    kind: "examples",
    title: "Resume Examples",
    description: "Resume examples by role. No examples are published yet.",
    h1: "Resume Examples",
    lead: "Examples by role and experience level will appear here once they are written and reviewed.",
    status: "planned",
    statusNote: "No examples are published yet.",
    sections: [],
  },
  {
    slug: "resume-templates",
    kind: "templates",
    title: "Resume Templates",
    description: "Resume layouts for common roles. Templates are in development.",
    h1: "Resume Templates",
    lead: "Simple, ATS-friendly layouts. Templates are being designed and tested for parsing.",
    status: "planned",
    statusNote: "No templates are published yet.",
    sections: [],
  },
  {
    slug: "cover-letter-generator",
    kind: "tool",
    title: "Cover Letter Generator",
    description: "Draft a cover letter for a role from your confirmed facts. In development.",
    h1: "Cover Letter Generator",
    lead: "Drafts a cover letter from your confirmed experience and the job description.",
    status: "planned",
    statusNote: "The generator is planned. It is not available yet.",
    sections: [],
  },
  {
    slug: "interview-question-generator",
    kind: "tool",
    title: "Interview Question Generator",
    description: "Practice questions for a role and experience level. In development.",
    h1: "Interview Question Generator",
    lead: "Generates practice questions based on the role and the skills in your resume.",
    status: "planned",
    statusNote: "The generator is planned. It is not available yet.",
    sections: [],
  },
  {
    slug: "github-profile-analyzer",
    kind: "tool",
    title: "GitHub Profile Analyzer",
    description: "Compare a public GitHub profile with the claims in your resume. Planned.",
    h1: "GitHub Profile Analyzer",
    lead: "Checks that the projects and languages on your resume match your public repositories. Read-only, with your consent.",
    status: "planned",
    statusNote: "Planned. Requires explicit consent and legal review before launch.",
    sections: [
      {
        heading: "Principle",
        body: "Results use neutral wording. A missing repository is reported as not found in public repositories, not as a false claim.",
      },
    ],
  },
  {
    slug: "portfolio-analyzer",
    kind: "tool",
    title: "Portfolio Analyzer",
    description: "Review a project portfolio for clarity and evidence. Planned.",
    h1: "Portfolio Analyzer",
    lead: "Reviews project write-ups for clarity, scope and evidence of results.",
    status: "planned",
    statusNote: "Planned. Not available yet.",
    sections: [],
  },
  {
    slug: "blog",
    kind: "blog",
    title: "Blog",
    description: "Career and resume guides from ResumeIntel AI. No articles are published yet.",
    h1: "Blog",
    lead: "Practical guides on resumes, applicant tracking systems and job searching.",
    status: "planned",
    statusNote: "No articles are published yet.",
    sections: [],
  },
  {
    slug: "privacy-policy",
    kind: "legal",
    title: "Privacy Policy",
    description: "How ResumeIntel AI collects, uses and deletes personal data.",
    h1: "Privacy Policy",
    lead: "Draft. This policy must be reviewed by counsel before the service accepts real resumes.",
    status: "planned",
    statusNote: "DRAFT: not legally reviewed. Do not rely on this text.",
    sections: [
      {
        heading: "What we will collect",
        body: "Account details, the resume files you upload, and the job descriptions you paste. Demo uploads are not stored.",
      },
      {
        heading: "Your choices",
        body: "You will be able to export and delete your data. Deletion completes within 30 days, as planned in the product requirements.",
      },
    ],
  },
  {
    slug: "terms-and-conditions",
    kind: "legal",
    title: "Terms and Conditions",
    description: "The terms for using ResumeIntel AI.",
    h1: "Terms and Conditions",
    lead: "Draft. These terms must be reviewed by counsel before launch.",
    status: "planned",
    statusNote: "DRAFT: not legally reviewed. Do not rely on this text.",
    sections: [
      {
        heading: "No guarantee",
        body: "ResumeIntel AI does not guarantee interviews, job offers or any hiring outcome. Scores and suggestions are indicators.",
      },
    ],
  },
];

export function getPage(slug: string): PageDefinition | undefined {
  return pages.find((page) => page.slug === slug);
}

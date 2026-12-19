/**
 * SYNTHETIC DEMO DATA. Every value here is invented for illustration.
 * It is not a real user, company, review, or measured result, and it must be labelled
 * "Synthetic demo" wherever it is shown.
 */

export const DEMO_LABEL = "Synthetic demo data: illustrative only, not a real candidate or result.";

export const sampleResume = {
  name: "Alex Morgan (demo)",
  role: "Software Engineer (demo)",
  summary: "Full-stack engineer who builds web applications with Python and TypeScript.",
  bullets: [
    {
      id: "b1",
      text: "Worked on the team that built the reporting feature.",
      section: "Experience",
    },
    {
      id: "b2",
      text: "Reduced API response time by 35% by adding a Redis cache.",
      section: "Experience",
    },
    {
      id: "b3",
      text: "Responsible for code reviews and mentoring two junior developers.",
      section: "Experience",
    },
    {
      id: "b4",
      text: "Built CI pipelines in GitHub Actions for three services.",
      section: "Experience",
    },
  ],
} as const;

export interface AnalysisCheck {
  id: string;
  label: string;
  status: "pass" | "warn" | "fail";
  detail: string;
}

/** Results for the sample resume above. Shown only in demo components. */
export const sampleChecks: AnalysisCheck[] = [
  {
    id: "contact",
    label: "Contact details present",
    status: "pass",
    detail: "Name, email and location found in the header.",
  },
  {
    id: "headings",
    label: "Standard section headings",
    status: "pass",
    detail: "Experience, Skills and Education detected.",
  },
  {
    id: "metrics",
    label: "Quantified achievements",
    status: "warn",
    detail: "Only one bullet includes a number. Add scale or outcome to the others.",
  },
  {
    id: "verbs",
    label: "Strong action verbs",
    status: "warn",
    detail: "“Worked on” and “Responsible for” are vague. Use a specific verb.",
  },
  {
    id: "keywords",
    label: "Keywords for the target role",
    status: "fail",
    detail: "Common terms for this role, such as “Python” and “REST API”, are missing from skills.",
  },
];

export const sampleScores = {
  overall: 61,
  categories: [
    { label: "Format and structure", value: 82 },
    { label: "Impact and metrics", value: 45 },
    { label: "Keywords", value: 48 },
    { label: "Clarity", value: 70 },
  ],
} as const;

/** Heatmap sections: a demo-only mapping from section to strength (0–100). */
export const sampleHeatmap = [
  { section: "Summary", strength: 55, note: "Generic opening. Name the role and one strength." },
  { section: "Experience: bullet 1", strength: 25, note: "No outcome or scope." },
  {
    section: "Experience: bullet 2",
    strength: 90,
    note: "Specific action with a measured result.",
  },
  { section: "Experience: bullet 3", strength: 35, note: "Responsibility, not an achievement." },
  { section: "Experience: bullet 4", strength: 70, note: "Concrete tool named; add impact." },
  { section: "Skills", strength: 40, note: "Missing role-specific keywords." },
  { section: "Education", strength: 80, note: "Clear and complete." },
];

export const beforeAfter = {
  before: "Worked on the team that built the reporting feature.",
  after:
    "Built the reporting feature with two engineers, shipping it to 3 internal teams. (Replace with your real scope and outcome.)",
  explanation:
    "The rewrite is a template. It adds structure (what you did, with whom, the outcome). It must only use facts you can verify.",
};

export const sampleJobMatch = {
  title: "Backend Engineer (demo job description)",
  matched: ["Python", "REST APIs", "CI/CD"],
  missing: ["PostgreSQL", "Celery", "Docker"],
  matchPercent: 58,
};

export const sampleSkillGap = [
  { skill: "PostgreSQL", level: 20, target: 80 },
  { skill: "Docker", level: 35, target: 75 },
  { skill: "Celery", level: 10, target: 60 },
];

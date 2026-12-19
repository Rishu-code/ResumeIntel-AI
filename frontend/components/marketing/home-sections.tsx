import { Briefcase, Compass, FileSearch, Gauge, Layers, Target, Wand2 } from "lucide-react";
import Link from "next/link";

import { SampleAnalysis, HomeUpload } from "@/components/marketing/interactive-sections";
import { ScoreIndicator } from "@/components/feedback/score-indicator";
import { Badge, Progress } from "@/components/ui/feedback-primitives";
import {
  Card,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { buttonClass } from "@/components/ui/button";
import { Section } from "@/components/layout/page-shell";
import { beforeAfter, DEMO_LABEL, sampleHeatmap, sampleScores } from "@/content/demo-data";
import { cn } from "@/lib/utils";

export function Hero() {
  return (
    <section aria-labelledby="hero-heading" className="relative overflow-hidden">
      <div
        aria-hidden="true"
        className="from-primary/10 via-secondary/5 absolute inset-0 -z-10 bg-gradient-to-b to-transparent"
      />
      <div className="mx-auto grid max-w-7xl gap-12 px-4 pt-16 pb-12 sm:px-6 lg:grid-cols-2 lg:items-center lg:pt-24">
        <div>
          <p className="text-primary text-sm font-semibold tracking-wide uppercase">
            {"Analyze. Optimize. Upskill. Get Hired."}
          </p>
          <h1
            id="hero-heading"
            className="mt-4 text-4xl font-bold tracking-tight text-balance sm:text-5xl lg:text-6xl"
          >
            Turn Your Resume Into Your Next Career Opportunity.
          </h1>
          <p className="text-muted-foreground mt-6 max-w-xl text-lg">
            See how your resume reads to applicant tracking systems and to recruiters, understand
            each score, and match your experience to the roles you want.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link href="/resume-analyzer" className={buttonClass("primary", "lg")}>
              Analyze My Resume
            </Link>
            <a href="#sample-analysis" className={buttonClass("outline", "lg")}>
              Explore Demo
            </a>
          </div>
          <p className="text-muted-foreground mt-4 text-sm">
            The analyzer is in development. Today you can try the upload checks and the synthetic
            demo.
          </p>
        </div>
        <div className="border-border bg-card rounded-2xl border p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <p className="text-sm font-semibold">Preview score card</p>
            <Badge tone="warning">Synthetic demo</Badge>
          </div>
          <div className="mt-6 flex flex-col items-center gap-6 sm:flex-row sm:justify-around">
            <ScoreIndicator score={sampleScores.overall} label="Demo resume score" size={140} />
            <div className="w-full max-w-xs space-y-3">
              {sampleScores.categories.slice(0, 3).map((category) => (
                <Progress
                  key={category.label}
                  label={category.label}
                  value={category.value}
                  tone="primary"
                />
              ))}
            </div>
          </div>
          <p className="text-muted-foreground mt-6 text-xs">{DEMO_LABEL}</p>
        </div>
      </div>
    </section>
  );
}

export function UploadSection() {
  return (
    <Section
      id="upload"
      heading="Start with your resume"
      lead="Drag a PDF or DOCX here to check the file. The analysis itself is not available yet."
    >
      <div className="max-w-2xl">
        <HomeUpload />
      </div>
    </Section>
  );
}

export function SampleAnalysisSection() {
  return (
    <Section
      id="sample-analysis"
      heading="See a sample analysis"
      lead="A worked example on a synthetic resume. Use the tabs to explore each view."
    >
      <div className="max-w-4xl">
        <SampleAnalysis />
      </div>
    </Section>
  );
}

const features = [
  {
    icon: FileSearch,
    title: "Explainable checks",
    text: "Each finding points to the line it refers to, with the reason it matters.",
  },
  {
    icon: Gauge,
    title: "ATS-style scoring",
    text: "A 0–100 score with category breakdowns. Formula is published and versioned.",
  },
  {
    icon: Target,
    title: "Job matching",
    text: "Compare your resume with a job description and see what is missing.",
  },
  {
    icon: Wand2,
    title: "Guided rewrites",
    text: "Suggestions that never add metrics or employers you did not provide.",
  },
  {
    icon: Compass,
    title: "Skill gap paths",
    text: "See the skills missing for a target role and the order to learn them.",
  },
  {
    icon: Layers,
    title: "Version history",
    text: "Track each revision so you can see what changed and why the score moved.",
  },
];

export function FeaturesSection() {
  return (
    <Section
      id="features-grid"
      heading="Product features"
      lead="Features are marked live or planned on the features page. Nothing here is a guarantee of results."
    >
      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {features.map(({ icon: Icon, title, text }) => (
          <li key={title}>
            <Card className="h-full">
              <CardContent className="pt-6">
                <Icon className="text-primary size-6" aria-hidden="true" />
                <h3 className="mt-4 font-semibold">{title}</h3>
                <p className="text-muted-foreground mt-2 text-sm">{text}</p>
              </CardContent>
            </Card>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const steps = [
  { title: "Upload", text: "Add a PDF or DOCX file, or paste your text." },
  { title: "Review", text: "Read each check with the line it refers to." },
  { title: "Improve", text: "Accept or reject each suggestion. Nothing is added without you." },
  { title: "Apply", text: "Match the result to a job and track the next version." },
];

export function HowItWorksSection() {
  return (
    <Section id="how-it-works" heading="How it works" lead="Four steps from file to next version.">
      <ol className="grid gap-5 md:grid-cols-4">
        {steps.map((step, index) => (
          <li key={step.title} className="border-border bg-card rounded-xl border p-6">
            <span className="bg-primary/10 text-primary flex size-9 items-center justify-center rounded-full text-sm font-bold">
              {index + 1}
            </span>
            <h3 className="mt-4 font-semibold">{step.title}</h3>
            <p className="text-muted-foreground mt-2 text-sm">{step.text}</p>
          </li>
        ))}
      </ol>
    </Section>
  );
}

export function AtsDemoSection() {
  return (
    <Section
      id="ats-demo"
      heading="ATS score demonstration"
      lead="How a score is shown. The numbers are from the synthetic sample resume."
    >
      <div className="grid gap-8 lg:grid-cols-[auto_1fr] lg:items-center">
        <ScoreIndicator score={sampleScores.overall} label="Demo ATS-style score" size={160} />
        <div className="space-y-4">
          {sampleScores.categories.map((category) => (
            <Progress
              key={category.label}
              label={category.label}
              value={category.value}
              tone={category.value >= 70 ? "success" : category.value >= 50 ? "warning" : "error"}
            />
          ))}
          <p className="text-muted-foreground text-xs">
            {DEMO_LABEL} Bars use text labels; colour is not the only signal.
          </p>
        </div>
      </div>
    </Section>
  );
}

function heatBand(strength: number) {
  if (strength >= 75) return { label: "Strong", bar: "bg-success", text: "text-success-text" };
  if (strength >= 50) return { label: "Adequate", bar: "bg-primary", text: "text-primary" };
  if (strength >= 30) return { label: "Weak", bar: "bg-warning", text: "text-warning-text" };
  return { label: "Missing impact", bar: "bg-error", text: "text-error-text" };
}

export function HeatmapSection() {
  return (
    <Section
      id="heatmap"
      heading="Resume heatmap"
      lead="Each section is marked by how strongly it supports your application. Labels accompany every colour."
    >
      <Card>
        <CardContent className="pt-6">
          <ul className="flex flex-col gap-3">
            {sampleHeatmap.map((row) => {
              const band = heatBand(row.strength);
              return (
                <li
                  key={row.section}
                  className="grid gap-2 sm:grid-cols-[14rem_1fr_9rem] sm:items-center"
                >
                  <span className="text-sm font-medium">{row.section}</span>
                  <div
                    role="img"
                    aria-label={`${row.section}: ${band.label}, strength ${row.strength} of 100`}
                    className="bg-muted h-3 w-full overflow-hidden rounded-full"
                  >
                    <div
                      className={cn("h-full rounded-full", band.bar)}
                      style={{ width: `${row.strength}%` }}
                    />
                  </div>
                  <span className={cn("text-xs font-semibold", band.text)}>{band.label}</span>
                  <p className="text-muted-foreground text-xs sm:col-span-3">{row.note}</p>
                </li>
              );
            })}
          </ul>
          <p className="text-muted-foreground mt-6 text-xs">{DEMO_LABEL}</p>
        </CardContent>
      </Card>
    </Section>
  );
}

export function BeforeAfterSection() {
  return (
    <Section
      id="before-after"
      heading="Before and after"
      lead="An example rewrite. It is a template: replace the bracketed text with facts you can verify."
    >
      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Before</CardTitle>
            <CardDescription>Original line from the demo resume.</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="bg-background rounded-lg p-4 text-sm">{beforeAfter.before}</p>
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>After (template)</CardTitle>
            <CardDescription>{beforeAfter.explanation}</CardDescription>
          </CardHeader>
          <CardContent>
            <p className="bg-background rounded-lg p-4 text-sm">{beforeAfter.after}</p>
          </CardContent>
        </Card>
      </div>
    </Section>
  );
}

const careerFeatures = [
  {
    icon: Briefcase,
    title: "Role-aware guidance",
    text: "Advice tailored to the role you choose, not generic tips.",
  },
  {
    icon: Compass,
    title: "Learning paths (planned)",
    text: "Ordered steps to close skill gaps, with sources for each step.",
  },
];

export function CareerSection() {
  return (
    <Section
      id="career"
      heading="Career intelligence"
      lead="Planned features that connect your resume to your next step. None of these are live yet."
    >
      <ul className="grid gap-5 md:grid-cols-2">
        {careerFeatures.map(({ icon: Icon, title, text }) => (
          <li key={title}>
            <Card className="h-full">
              <CardContent className="flex gap-4 pt-6">
                <Icon className="text-secondary mt-1 size-6 shrink-0" aria-hidden="true" />
                <div>
                  <h3 className="font-semibold">{title}</h3>
                  <p className="text-muted-foreground mt-1 text-sm">{text}</p>
                </div>
              </CardContent>
            </Card>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const roles = [
  "Software engineering",
  "Data analysis",
  "Product management",
  "Marketing",
  "Nursing",
  "Finance",
  "Customer success",
  "Teaching",
];

export function RolesSection() {
  return (
    <Section
      id="roles"
      heading="Supported job roles"
      lead="Roles we plan to support first. Role-specific checks are in development."
    >
      <ul className="flex flex-wrap gap-2" aria-label="Planned role categories">
        {roles.map((role) => (
          <li key={role}>
            <Badge tone="neutral" className="px-3 py-1.5 text-sm">
              {role}
            </Badge>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const freeTools = [
  {
    href: "/ats-resume-checker",
    title: "ATS Resume Checker",
    text: "Formatting and parsing checks. In development.",
  },
  {
    href: "/resume-score-checker",
    title: "Resume Score Checker",
    text: "Score with category breakdown. In development.",
  },
  {
    href: "/job-description-matcher",
    title: "Job Description Matcher",
    text: "Matched and missing terms. In development.",
  },
  {
    href: "/interview-question-generator",
    title: "Interview Questions",
    text: "Practice questions by role. In development.",
  },
];

export function FreeToolsSection() {
  return (
    <Section
      id="free-tools"
      heading="Free AI tools"
      lead="The tools below are planned. Each page says what is live."
    >
      <ul className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {freeTools.map((tool) => (
          <li key={tool.href}>
            <Link
              href={tool.href as never}
              className="border-border bg-card hover:border-primary focus-visible:ring-ring block h-full rounded-xl border p-6 focus-visible:ring-2 focus-visible:outline-none"
            >
              <h3 className="font-semibold">{tool.title}</h3>
              <p className="text-muted-foreground mt-2 text-sm">{tool.text}</p>
            </Link>
          </li>
        ))}
      </ul>
    </Section>
  );
}

const plans = [
  {
    name: "Free",
    summary: "Upload checks and the demo. Core features are planned for the free tier.",
    items: ["File checks and demo", "Planned: basic score", "Planned: limited monthly analyses"],
  },
  {
    name: "Pro",
    summary: "For active job seekers who want full analysis and version history.",
    items: [
      "Planned: full analysis and evidence links",
      "Planned: job matching",
      "Planned: version history",
    ],
  },
  {
    name: "Team",
    summary:
      "For career coaches and career centres. Designed later, after the individual product works.",
    items: ["Planned: batch review", "Planned: shared reports", "Planned: admin controls"],
  },
];

export function PricingPreview() {
  return (
    <Section
      id="pricing"
      heading="Pricing"
      lead="Prices are not set yet. Plan details below may change before launch; we will announce final prices before any charge."
    >
      <ul className="grid gap-5 md:grid-cols-3">
        {plans.map((plan) => (
          <li key={plan.name}>
            <Card className="flex h-full flex-col">
              <CardHeader>
                <CardTitle>{plan.name}</CardTitle>
                <CardDescription>{plan.summary}</CardDescription>
              </CardHeader>
              <CardContent className="flex-1">
                <p className="text-muted-foreground text-sm font-semibold">
                  Price: to be announced
                </p>
                <ul className="mt-4 list-disc space-y-1 pl-5 text-sm">
                  {plan.items.map((item) => (
                    <li key={item}>{item}</li>
                  ))}
                </ul>
              </CardContent>
              <CardFooter>
                <Link href="/pricing" className={buttonClass("outline", "md")}>
                  Compare plans
                </Link>
              </CardFooter>
            </Card>
          </li>
        ))}
      </ul>
    </Section>
  );
}

export const faqItems = [
  {
    question: "Is ResumeIntel AI free?",
    answer:
      "The upload checks and demos are free. Final pricing for other features will be announced before any charge. The free tier is planned but not yet set.",
  },
  {
    question: "Does a high score guarantee an interview?",
    answer:
      "No. Scores and suggestions are indicators. They do not guarantee interviews, offers or any hiring outcome.",
  },
  {
    question: "Will the tool write experience I do not have?",
    answer:
      "No. The planned builder asks you to confirm each line. Suggestions must not add metrics, employers or tools you did not provide.",
  },
  {
    question: "Which file types can I upload?",
    answer:
      "PDF and DOCX up to 5 MB. The file is checked in your browser and is not stored by the demo.",
  },
  {
    question: "What does ATS mean?",
    answer:
      "Applicant tracking system: software many employers use to store and filter applications. Different systems behave differently.",
  },
  {
    question: "Is the sample analysis real?",
    answer: "No. The sample resume, scores and feedback are synthetic and labelled as demo data.",
  },
];

export function FaqSection() {
  return (
    <Section
      id="faq"
      heading="Frequently asked questions"
      lead="Straight answers about what works today."
    >
      <div className="divide-border border-border bg-card max-w-3xl divide-y rounded-xl border">
        {faqItems.map((item) => (
          <details key={item.question} className="group p-5">
            <summary className="focus-visible:ring-ring flex cursor-pointer list-none items-center justify-between gap-4 font-semibold focus-visible:ring-2 focus-visible:outline-none">
              {item.question}
              <span
                aria-hidden="true"
                className="text-muted-foreground transition-transform group-open:rotate-45"
              >
                +
              </span>
            </summary>
            <p className="text-muted-foreground mt-3 text-sm">{item.answer}</p>
          </details>
        ))}
      </div>
    </Section>
  );
}

export function FinalCta() {
  return (
    <section
      aria-labelledby="final-cta-heading"
      className="from-primary to-secondary my-16 rounded-3xl bg-gradient-to-r px-6 py-14 text-center text-white sm:px-12"
    >
      <h2
        id="final-cta-heading"
        className="text-3xl font-bold tracking-tight text-balance sm:text-4xl"
      >
        Ready to see where your resume stands?
      </h2>
      <p className="mx-auto mt-4 max-w-2xl text-white/90">
        Start with the file checks, or explore the synthetic demo first.
      </p>
      <div className="mt-8 flex flex-wrap justify-center gap-3">
        <Link
          href="/resume-analyzer"
          className="text-primary inline-flex h-12 items-center justify-center rounded-lg bg-white px-6 text-base font-semibold hover:bg-white/90 focus-visible:ring-2 focus-visible:ring-white focus-visible:outline-none"
        >
          Analyze My Resume
        </Link>
        <a
          href="#sample-analysis"
          className="inline-flex h-12 items-center justify-center rounded-lg border border-white/60 px-6 text-base font-semibold text-white hover:bg-white/10 focus-visible:ring-2 focus-visible:ring-white focus-visible:outline-none"
        >
          Explore Demo
        </a>
      </div>
    </section>
  );
}

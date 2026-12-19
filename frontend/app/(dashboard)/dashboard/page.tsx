import type { Metadata } from "next";

import { ScoreIndicator } from "@/components/feedback/score-indicator";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, Progress } from "@/components/ui/feedback-primitives";
import { SystemStatusCard } from "@/features/system-status/system-status-card";
import { DEMO_LABEL, sampleChecks, sampleScores, sampleSkillGap } from "@/content/demo-data";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Dashboard",
  description: "Your ResumeIntel AI dashboard.",
  path: "/dashboard",
  noIndex: true,
});

/**
 * Overview of the dashboard. Backend status is live. Everything else is synthetic demo data,
 * labelled as such, because the analysis pipeline and user accounts are not built yet.
 */
export default function DashboardPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
        <p className="text-muted-foreground mt-1 text-sm">{DEMO_LABEL}</p>
      </header>

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Resume score</CardTitle>
              <Badge tone="warning">Synthetic</Badge>
            </div>
            <CardDescription>Demo resume: “Alex Morgan (demo)”.</CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center">
            <ScoreIndicator score={sampleScores.overall} label="Demo resume score" />
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Category breakdown</CardTitle>
              <Badge tone="warning">Synthetic</Badge>
            </div>
            <CardDescription>Bars show each category. Labels show the number.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-5 sm:grid-cols-2">
            {sampleScores.categories.map((category) => (
              <Progress
                key={category.label}
                label={category.label}
                value={category.value}
                tone={category.value >= 70 ? "success" : category.value >= 50 ? "warning" : "error"}
              />
            ))}
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Checks</CardTitle>
              <Badge tone="warning">Synthetic</Badge>
            </div>
          </CardHeader>
          <CardContent>
            <ul className="divide-border divide-y">
              {sampleChecks.map((check) => (
                <li
                  key={check.id}
                  className="flex flex-col gap-1 py-3 sm:flex-row sm:items-center sm:justify-between"
                >
                  <span className="text-sm font-medium">{check.label}</span>
                  <span className="text-muted-foreground text-sm">
                    {check.status === "pass"
                      ? "Pass"
                      : check.status === "warn"
                        ? "Needs work"
                        : "Missing"}
                  </span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>Skill gaps</CardTitle>
              <Badge tone="warning">Synthetic</Badge>
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {sampleSkillGap.map((gap) => (
              <Progress
                key={gap.skill}
                label={`${gap.skill} (current vs target ${gap.target})`}
                value={gap.level}
                tone="primary"
              />
            ))}
          </CardContent>
        </Card>

        <div className="lg:col-span-3">
          <SystemStatusCard />
        </div>
      </div>
    </div>
  );
}

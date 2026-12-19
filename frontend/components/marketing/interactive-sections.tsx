"use client";

import { CheckCircle2, CircleAlert, CircleX } from "lucide-react";

import { Badge, Progress } from "@/components/ui/feedback-primitives";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, type TabItem } from "@/components/ui/tabs";
import { ScoreIndicator } from "@/components/feedback/score-indicator";
import { ResumeUpload } from "@/components/upload/resume-upload";
import {
  DEMO_LABEL,
  sampleChecks,
  sampleResume,
  sampleScores,
  type AnalysisCheck,
} from "@/content/demo-data";
import { showToast } from "@/stores/toast-store";

const statusIcon = {
  pass: { Icon: CheckCircle2, tone: "text-success-text", label: "Pass" },
  warn: { Icon: CircleAlert, tone: "text-warning-text", label: "Needs work" },
  fail: { Icon: CircleX, tone: "text-error-text", label: "Missing" },
} as const;

function CheckList({ checks }: { checks: AnalysisCheck[] }) {
  return (
    <ul className="flex flex-col gap-3">
      {checks.map((check) => {
        const { Icon, tone, label } = statusIcon[check.status];
        return (
          <li key={check.id} className="border-border flex gap-3 rounded-lg border p-3">
            <Icon className={`mt-0.5 size-5 shrink-0 ${tone}`} aria-hidden="true" />
            <div>
              <p className="text-sm font-semibold">
                {check.label} <span className={`ml-1 text-xs font-medium ${tone}`}>({label})</span>
              </p>
              <p className="text-muted-foreground mt-0.5 text-sm">{check.detail}</p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}

/** Interactive sample analysis. Uses synthetic data only; the tabs demonstrate the layout. */
export function SampleAnalysis() {
  const items: TabItem[] = [
    {
      id: "checks",
      label: "Checks",
      content: <CheckList checks={sampleChecks} />,
    },
    {
      id: "score",
      label: "Score",
      content: (
        <div className="grid gap-6 sm:grid-cols-[auto_1fr] sm:items-center">
          <ScoreIndicator score={sampleScores.overall} label="Demo resume score" />
          <div className="flex flex-col gap-4">
            {sampleScores.categories.map((category) => (
              <Progress
                key={category.label}
                label={category.label}
                value={category.value}
                tone={
                  category.value >= 80 ? "success" : category.value >= 60 ? "primary" : "warning"
                }
              />
            ))}
          </div>
        </div>
      ),
    },
    {
      id: "resume",
      label: "Resume excerpt",
      content: (
        <div className="border-border bg-background rounded-lg border p-4 font-mono text-sm leading-relaxed">
          <p className="font-semibold">{sampleResume.name}</p>
          <p className="text-muted-foreground">{sampleResume.role}</p>
          <p className="mt-3">{sampleResume.summary}</p>
          <ul className="mt-3 list-disc space-y-1 pl-5">
            {sampleResume.bullets.map((bullet) => (
              <li key={bullet.id}>{bullet.text}</li>
            ))}
          </ul>
        </div>
      ),
    },
  ];

  return (
    <Card>
      <CardHeader>
        <div className="flex flex-wrap items-center gap-2">
          <Badge tone="warning">Synthetic demo</Badge>
        </div>
        <CardTitle>Sample analysis</CardTitle>
        <CardDescription>{DEMO_LABEL}</CardDescription>
      </CardHeader>
      <CardContent>
        <Tabs items={items} label="Sample analysis views" />
      </CardContent>
    </Card>
  );
}

/** Upload that validates the file. The analysis engine is not connected, so nothing is scored. */
export function HomeUpload() {
  return (
    <ResumeUpload
      onFileAccepted={(file) => {
        showToast(`${file.name} passed the file checks. Analysis is not connected yet.`, "info");
      }}
    />
  );
}

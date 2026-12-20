"use client";

import { useMemo, useState } from "react";

import { Badge } from "@/components/ui/feedback-primitives";
import { CATEGORY_LABELS } from "@/features/analysis/analysis-charts";
import type { AnalysisIssue, IssueSeverity } from "@/types/analysis";

export const SEVERITY_LABELS: Record<IssueSeverity, string> = {
  critical: "Critical",
  high: "High priority",
  medium: "Medium priority",
  low: "Low priority",
  passed: "Passed",
};

const SEVERITY_TONES = {
  critical: "error",
  high: "warning",
  medium: "accent",
  low: "primary",
  passed: "success",
} as const;

/** Issue list with severity and category filters. Every row states its severity in text. */
export function IssueList({ issues }: { issues: AnalysisIssue[] }) {
  const [severity, setSeverity] = useState<"all" | IssueSeverity>("all");
  const [category, setCategory] = useState<"all" | string>("all");

  const categories = useMemo(
    () => Array.from(new Set(issues.map((i) => i.category))).sort(),
    [issues],
  );
  const visible = issues.filter(
    (i) =>
      (severity === "all" || i.severity === severity) &&
      (category === "all" || i.category === category),
  );

  return (
    <div className="grid gap-4">
      <div className="flex flex-wrap gap-3">
        <label className="grid gap-1 text-sm">
          <span className="text-muted-foreground">Severity</span>
          <select
            aria-label="Filter by severity"
            value={severity}
            onChange={(event) => setSeverity(event.target.value as "all" | IssueSeverity)}
            className="border-border bg-card rounded-md border px-2 py-1"
          >
            <option value="all">All severities</option>
            {(["critical", "high", "medium", "low"] as const).map((s) => (
              <option key={s} value={s}>
                {SEVERITY_LABELS[s]}
              </option>
            ))}
          </select>
        </label>
        <label className="grid gap-1 text-sm">
          <span className="text-muted-foreground">Category</span>
          <select
            aria-label="Filter by category"
            value={category}
            onChange={(event) => setCategory(event.target.value)}
            className="border-border bg-card rounded-md border px-2 py-1"
          >
            <option value="all">All categories</option>
            {categories.map((c) => (
              <option key={c} value={c}>
                {CATEGORY_LABELS[c] ?? c}
              </option>
            ))}
          </select>
        </label>
      </div>

      <p className="text-muted-foreground text-sm" aria-live="polite">
        Showing {visible.length} of {issues.length} issues.
      </p>

      <ul className="grid gap-3">
        {visible.map((issue) => (
          <li key={issue.id} className="border-border rounded-lg border p-4">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone={SEVERITY_TONES[issue.severity]}>{SEVERITY_LABELS[issue.severity]}</Badge>
              <span className="text-muted-foreground text-xs">
                {issue.issue_id} · {CATEGORY_LABELS[issue.category] ?? issue.category}
              </span>
              <span className="text-muted-foreground ml-auto text-xs">
                Estimated impact: −{Number(issue.score_impact).toFixed(2)} points
              </span>
            </div>
            <p className="mt-2 text-sm font-medium">{issue.message}</p>
            {issue.source_text ? (
              <blockquote className="border-border text-muted-foreground mt-2 border-l-2 pl-3 text-sm">
                Original text: “{issue.source_text}”
              </blockquote>
            ) : null}
            {issue.explanation ? <p className="mt-2 text-sm">{issue.explanation}</p> : null}
            {issue.suggestion ? (
              <p className="mt-2 text-sm">
                <span className="font-semibold">Suggested improvement: </span>
                {issue.suggestion}
              </p>
            ) : null}
            <p className="text-muted-foreground mt-2 text-xs">
              Evidence: {issue.evidence_ref || "not applicable"} · Confidence: {issue.confidence}
            </p>
          </li>
        ))}
      </ul>
      {visible.length === 0 ? (
        <p className="text-muted-foreground text-sm">No issues match these filters.</p>
      ) : null}
    </div>
  );
}

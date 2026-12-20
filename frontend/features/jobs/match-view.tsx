"use client";

import { useMemo, useState } from "react";

import { Badge, Progress } from "@/components/ui/feedback-primitives";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  COMPONENT_LABELS,
  CONFIDENCE_LABELS,
  STATUS_LABELS,
  STATUS_TONES,
} from "@/features/jobs/labels";
import type { JobMatch, MatchResult, RequirementStatus } from "@/types/jobs";

const FILTERS: ("all" | RequirementStatus)[] = [
  "all",
  "met",
  "transferable",
  "missing",
  "uncertain",
];

function ChipList({ items, empty }: { items: string[]; empty: string }) {
  if (items.length === 0) {
    return <p className="text-muted-foreground text-sm">{empty}</p>;
  }
  return (
    <ul className="flex flex-wrap gap-2">
      {items.map((item) => (
        <li key={item}>
          <Badge tone="neutral">{item}</Badge>
        </li>
      ))}
    </ul>
  );
}

/** Shows one match. The score is a textual match estimate, never a hiring probability. */
export function MatchView({ match }: { match: JobMatch }) {
  const result = match.result as Partial<MatchResult>;
  const [filter, setFilter] = useState<"all" | RequirementStatus>("all");
  const rows = useMemo(
    () => (result.evidence_matrix ?? []).filter((row) => filter === "all" || row.status === filter),
    [result.evidence_matrix, filter],
  );

  if (match.status !== "completed" || result.score === undefined) {
    return (
      <Card>
        <CardContent className="pt-6">
          <p className="text-sm">This match has not completed.</p>
        </CardContent>
      </Card>
    );
  }

  const components = Object.entries(result.components ?? {});
  return (
    <div className="flex flex-col gap-6">
      <Card>
        <CardHeader>
          <CardTitle>Match estimate</CardTitle>
          <CardDescription>{result.disclaimer}</CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-6 md:flex-row md:items-start">
          <div className="flex flex-col">
            <span className="text-4xl font-semibold tabular-nums" aria-label="Match estimate score">
              {result.score === null ? "Not scored" : `${Math.round(result.score ?? 0)} / 100`}
            </span>
            <span className="text-muted-foreground mt-1 text-sm">
              Confidence {Math.round((result.confidence ?? 0) * 100)}% of rubric weight could be
              read
            </span>
          </div>
          <div className="grid flex-1 gap-4">
            {components.map(([name, component]) => (
              <div key={name} className="flex flex-col gap-1">
                <div className="flex justify-between text-sm">
                  <span>{COMPONENT_LABELS[name] ?? name}</span>
                  <span className="text-muted-foreground tabular-nums">
                    {component.applicable && component.score !== null
                      ? `${Math.round(component.score)}`
                      : "Not enough information"}
                    {" · weight "}
                    {Math.round(component.weight * 100)}%
                  </span>
                </div>
                {component.applicable && component.score !== null ? (
                  <Progress value={component.score} label={COMPONENT_LABELS[name] ?? name} />
                ) : null}
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Matched required skills</CardTitle>
          </CardHeader>
          <CardContent>
            <ChipList items={result.matched_skills ?? []} empty="No required skills found yet." />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Missing required skills</CardTitle>
            <CardDescription>Only add a skill if you have real experience with it.</CardDescription>
          </CardHeader>
          <CardContent>
            <ChipList
              items={result.missing_required_skills ?? []}
              empty="No required skills are missing."
            />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Missing preferred skills</CardTitle>
          </CardHeader>
          <CardContent>
            <ChipList
              items={result.missing_preferred_skills ?? []}
              empty="No preferred skills are missing."
            />
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Transferable skills</CardTitle>
            <CardDescription>Related skills in the resume that may count.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-1 text-sm">
              {(result.transferable_skills ?? []).map((item) => (
                <li key={item.skill}>
                  {item.skill}: related to {item.via.join(", ")}
                </li>
              ))}
              {(result.transferable_skills ?? []).length === 0 ? (
                <li className="text-muted-foreground">None found.</li>
              ) : null}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Requirement evidence</CardTitle>
          <CardDescription>
            Each row shows the resume line used, or states that none was found.
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div role="group" aria-label="Filter by status" className="flex flex-wrap gap-2">
            {FILTERS.map((option) => (
              <button
                key={option}
                type="button"
                aria-pressed={filter === option}
                onClick={() => setFilter(option)}
                className={`cursor-pointer rounded-full border px-3 py-1 text-sm ${
                  filter === option ? "border-primary bg-primary/10 font-semibold" : "border-border"
                }`}
              >
                {option === "all" ? "All" : STATUS_LABELS[option]}
              </button>
            ))}
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[640px] text-left text-sm">
              <thead className="text-muted-foreground border-b">
                <tr>
                  <th className="py-2 pr-3 font-medium">Requirement</th>
                  <th className="py-2 pr-3 font-medium">Resume evidence</th>
                  <th className="py-2 pr-3 font-medium">Status</th>
                  <th className="py-2 pr-3 font-medium">Confidence</th>
                  <th className="py-2 font-medium">Explanation and next step</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((row, index) => (
                  <tr key={`${row.requirement}-${index}`} className="border-b align-top">
                    <td className="py-3 pr-3 font-medium">{row.requirement}</td>
                    <td className="text-muted-foreground py-3 pr-3">
                      {row.resume_evidence || "None found"}
                      {row.source_line ? ` (line ${row.source_line})` : ""}
                    </td>
                    <td className="py-3 pr-3">
                      <Badge tone={STATUS_TONES[row.status]}>{STATUS_LABELS[row.status]}</Badge>
                    </td>
                    <td className="py-3 pr-3">{CONFIDENCE_LABELS[row.confidence]}</td>
                    <td className="py-3">
                      <p>{row.explanation}</p>
                      <p className="text-muted-foreground mt-1">{row.recommended_action}</p>
                    </td>
                  </tr>
                ))}
                {rows.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="text-muted-foreground py-6 text-center">
                      No requirements match this filter.
                    </td>
                  </tr>
                ) : null}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>

      {(result.uncertain_requirements ?? []).length > 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Could not verify</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="flex flex-col gap-2 text-sm">
              {(result.uncertain_requirements ?? []).map((item) => (
                <li key={item.requirement}>
                  <span className="font-medium">{item.requirement}:</span> {item.reason}
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ) : null}

      {(result.improvement_suggestions ?? []).length > 0 ? (
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Improvement suggestions</CardTitle>
            <CardDescription>
              Suggestions only describe gaps in the text. Do not add anything you have not done.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1 pl-5 text-sm">
              {(result.improvement_suggestions ?? []).map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ) : null}
    </div>
  );
}

"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, ErrorState } from "@/components/ui/feedback-primitives";
import { JobPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { intelligenceApi } from "@/services/intelligence-api";
import type { PipelineResponse } from "@/types/intelligence";

/**
 * Runs the resume pipeline on the latest version: ATS estimate, optional job match and the
 * suggestions it produced. The model is not used here; the deterministic path is shown.
 * Suggestions can be reviewed and applied in the optimizer panel.
 */
export function PipelinePanel({ resumeId }: { resumeId: string }) {
  const [jobId, setJobId] = useState("");
  const [result, setResult] = useState<PipelineResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);

  async function run() {
    setRunning(true);
    setError(null);
    try {
      setResult(await intelligenceApi.runPipeline(resumeId, jobId || undefined));
    } catch (err: unknown) {
      setError(errorMessage(err, "The pipeline could not run."));
    } finally {
      setRunning(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Resume pipeline</CardTitle>
        <CardDescription>
          Runs the ATS estimate and, if you pick a job, a match check on your latest version. These
          are estimates from fixed rules, not an employer ATS result.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <div className="grid items-end gap-4 sm:grid-cols-[1fr_auto]">
          <JobPicker
            id="pipeline-job"
            label="Target job (optional)"
            value={jobId}
            onChange={setJobId}
          />
          <Button onClick={run} loading={running}>
            {running ? "Running" : "Run pipeline"}
          </Button>
        </div>
        {error ? <ErrorState title="Pipeline failed" description={error} /> : null}
        {result ? <PipelineResult result={result} /> : null}
      </CardContent>
    </Card>
  );
}

function PipelineResult({ result }: { result: PipelineResponse }) {
  return (
    <div className="flex flex-col gap-6" aria-live="polite">
      <div className="flex flex-wrap items-center gap-3">
        <Badge tone={result.status === "completed" ? "success" : "error"}>
          {result.status === "completed" ? "Completed" : "Failed"}
        </Badge>
        {result.ats.overall !== null ? (
          <span className="text-sm">
            ATS estimate <strong>{result.ats.overall}</strong> out of 100
            {result.ats.confidence !== null ? `, coverage ${result.ats.confidence}%` : ""}
          </span>
        ) : null}
      </div>

      {result.errors.length > 0 ? (
        <ul className="text-error-text list-disc pl-5 text-sm">
          {result.errors.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      ) : null}

      {result.ats.issues.length > 0 ? (
        <section aria-labelledby="pipeline-issues" className="flex flex-col gap-2">
          <h3 id="pipeline-issues" className="text-base font-semibold">
            ATS issues ({result.ats.issues.length})
          </h3>
          <ul className="text-muted-foreground space-y-2 text-sm">
            {result.ats.issues.map((issue) => (
              <li key={issue.issue_id}>
                <span className="text-foreground font-medium">{issue.rule_code}:</span>{" "}
                {issue.message}
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {result.match ? (
        <section aria-labelledby="pipeline-match" className="flex flex-col gap-2">
          <h3 id="pipeline-match" className="text-base font-semibold">
            Job match estimate: {result.match.score}
          </h3>
          <p className="text-muted-foreground text-sm">{result.match.disclaimer}</p>
          <MatchList label="Matched skills" items={result.match.matched_skills} tone="success" />
          <MatchList
            label="Missing required skills"
            items={result.match.missing_required_skills}
            tone="warning"
          />
          <MatchList
            label="Missing preferred skills"
            items={result.match.missing_preferred_skills}
            tone="neutral"
          />
        </section>
      ) : null}

      <p className="text-muted-foreground text-sm">
        The pipeline produced {result.suggestions.length} suggestion(s) and rejected{" "}
        {result.rejected.length}. Review them in the optimizer below.
      </p>
    </div>
  );
}

function MatchList({
  label,
  items,
  tone,
}: {
  label: string;
  items: string[];
  tone: "success" | "warning" | "neutral";
}) {
  if (items.length === 0) return null;
  return (
    <div className="flex flex-col gap-2">
      <p className="text-sm font-medium">{label}</p>
      <div className="flex flex-wrap gap-2">
        {items.map((item) => (
          <Badge key={item} tone={tone}>
            {item}
          </Badge>
        ))}
      </div>
    </div>
  );
}

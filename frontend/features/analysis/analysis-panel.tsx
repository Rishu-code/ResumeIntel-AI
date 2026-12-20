"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ScoreIndicator } from "@/components/feedback/score-indicator";
import {
  Badge,
  EmptyState,
  ErrorState,
  Progress,
  Skeleton,
} from "@/components/ui/feedback-primitives";
import { CATEGORY_LABELS, CategoryRadar } from "@/features/analysis/analysis-charts";
import { IssueList } from "@/features/analysis/issue-list";
import { analysisApi, reportDownloadUrl } from "@/services/analysis-api";
import { ApiError } from "@/types/api";
import type { Analysis, AnalysisScore, ResumeReport } from "@/types/analysis";

interface Loaded {
  analysis: Analysis | null;
  reports: ResumeReport[];
}

type State =
  { status: "loading" } | { status: "error"; message: string } | ({ status: "ready" } & Loaded);

/** Loads the latest analysis. A 404 means "not analysed yet", which is an empty state, not an error. */
async function loadAnalysis(resumeId: string): Promise<Loaded> {
  let analysis: Analysis | null = null;
  try {
    analysis = await analysisApi.analysis(resumeId);
  } catch (error) {
    if (!(error instanceof ApiError && error.status === 404)) throw error;
  }
  const reports = analysis ? await analysisApi.reports(resumeId) : [];
  return { analysis, reports };
}

const DISCLAIMER =
  "These scores are estimates produced by ResumeIntel AI. They are not results from any employer's applicant tracking system.";

export function AnalysisPanel({ resumeId }: { resumeId: string }) {
  const [state, setState] = useState<State>({ status: "loading" });
  const [reloadTick, setReloadTick] = useState(0);
  const [busy, setBusy] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    loadAnalysis(resumeId)
      .then((loaded) => {
        if (active) setState({ status: "ready", ...loaded });
      })
      .catch((error: unknown) => {
        if (active) {
          setState({
            status: "error",
            message: error instanceof Error ? error.message : "Unknown error",
          });
        }
      });
    return () => {
      active = false;
    };
  }, [resumeId, reloadTick]);

  async function runAnalysis() {
    setBusy(true);
    setActionError(null);
    try {
      const analysis = await analysisApi.analyze(resumeId);
      const reports = await analysisApi.reports(resumeId);
      setState({ status: "ready", analysis, reports });
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "The analysis could not be run.");
    } finally {
      setBusy(false);
    }
  }

  async function makeReport() {
    setBusy(true);
    setActionError(null);
    try {
      const report = await analysisApi.createReport(resumeId);
      setState((current) =>
        current.status === "ready"
          ? { ...current, reports: [report, ...current.reports] }
          : current,
      );
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "The report could not be created.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section aria-labelledby="analysis-heading" className="grid gap-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 id="analysis-heading" className="text-lg font-semibold">
          Resume analysis
        </h2>
        {state.status === "ready" && state.analysis ? (
          <Button type="button" variant="outline" onClick={runAnalysis} disabled={busy}>
            {busy ? "Analysing…" : "Run analysis again"}
          </Button>
        ) : null}
      </div>
      <p className="text-muted-foreground text-sm">{DISCLAIMER}</p>

      {actionError ? <ErrorState description={actionError} /> : null}

      {state.status === "loading" ? (
        <div role="status" aria-label="Loading analysis" className="grid gap-3">
          <Skeleton className="h-40" />
          <Skeleton className="h-64" />
        </div>
      ) : null}

      {state.status === "error" ? (
        <ErrorState description={state.message} onRetry={() => setReloadTick((t) => t + 1)} />
      ) : null}

      {state.status === "ready" && !state.analysis ? (
        <EmptyState
          title="This resume has not been analysed yet"
          description="Run an analysis to see your overall score, category breakdown, issues and recommendations."
        />
      ) : null}

      {state.status === "ready" && !state.analysis ? (
        <div>
          <Button type="button" onClick={runAnalysis} disabled={busy}>
            {busy ? "Analysing…" : "Analyse this resume"}
          </Button>
        </div>
      ) : null}

      {state.status === "ready" && state.analysis?.status === "failed" ? (
        <ErrorState
          title="The analysis failed"
          description={`Error code: ${state.analysis.error_code || "unknown"}. Try running it again.`}
          onRetry={runAnalysis}
        />
      ) : null}

      {state.status === "ready" &&
      state.analysis?.status === "completed" &&
      state.analysis.score ? (
        <Completed
          analysis={state.analysis}
          score={state.analysis.score}
          reports={state.reports}
          busy={busy}
          onMakeReport={makeReport}
        />
      ) : null}
    </section>
  );
}

function Completed({
  analysis,
  score,
  reports,
  busy,
  onMakeReport,
}: {
  analysis: Analysis;
  score: AnalysisScore;
  reports: ResumeReport[];
  busy: boolean;
  onMakeReport: () => void;
}) {
  const categories = Object.entries(score.category_scores);
  const scored = categories.filter(([, c]) => c.score !== null);
  const issues = analysis.issues.filter((i) => i.severity !== "passed");
  const passed = analysis.issues.filter((i) => i.severity === "passed");
  const band = score.methodology.confidence_band ?? "unknown";

  return (
    <div className="grid gap-6">
      <div className="grid gap-6 lg:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Overall resume score</CardTitle>
            <CardDescription>
              Confidence in this score: {score.confidence}/100 ({band}).{" "}
              {score.methodology.mode === "job" ? "Job-targeted" : "General"} rubric, version{" "}
              {score.formula_version}.
            </CardDescription>
          </CardHeader>
          <CardContent className="flex justify-center">
            <ScoreIndicator score={score.overall} label="Overall resume score" />
          </CardContent>
        </Card>

        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle>Category scores</CardTitle>
            <CardDescription>Each bar and the chart show the same numbers.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4 md:grid-cols-2">
            <CategoryRadar
              scores={scored.map(([key, c]) => ({
                label: CATEGORY_LABELS[key] ?? key,
                score: c.score ?? 0,
              }))}
            />
            <div className="grid content-start gap-4">
              {categories.map(([key, c]) =>
                c.score === null ? (
                  <p key={key} className="text-muted-foreground text-sm">
                    {CATEGORY_LABELS[key] ?? key}: not evaluated for this resume
                  </p>
                ) : (
                  <Progress
                    key={key}
                    label={`${CATEGORY_LABELS[key] ?? key} (weight ${c.weight}%)`}
                    value={c.score}
                    tone={c.score >= 70 ? "success" : c.score >= 50 ? "warning" : "error"}
                  />
                ),
              )}
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Issues</CardTitle>
          <CardDescription>
            {issues.length} open issue(s). Filter by severity or category.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <IssueList issues={issues} />
        </CardContent>
      </Card>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Recommendations</CardTitle>
            <CardDescription>
              Ordered by priority. Each one lists the items it covers.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {analysis.recommendations.length === 0 ? (
              <p className="text-muted-foreground text-sm">No recommendations: no open issues.</p>
            ) : (
              <ol className="grid gap-3">
                {analysis.recommendations.map((rec) => (
                  <li key={rec.id} className="grid gap-1">
                    <span className="text-sm font-semibold">
                      <Badge
                        tone={
                          rec.priority <= 1 ? "error" : rec.priority === 2 ? "warning" : "neutral"
                        }
                      >
                        Priority {rec.priority}
                      </Badge>{" "}
                      {rec.title}
                    </span>
                    <span className="text-muted-foreground text-sm">{rec.body}</span>
                  </li>
                ))}
              </ol>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Passed checks</CardTitle>
            <CardDescription>{passed.length} check(s) fully met.</CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="grid list-disc gap-1 pl-5 text-sm">
              {passed.map((p) => (
                <li key={p.id}>{p.message}</li>
              ))}
            </ul>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>PDF report</CardTitle>
          <CardDescription>
            A report with the score, issues, recommendations, methodology and disclaimer.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4">
          <div>
            <Button type="button" onClick={onMakeReport} disabled={busy}>
              {busy ? "Working…" : "Generate PDF report"}
            </Button>
          </div>
          {reports.length === 0 ? (
            <p className="text-muted-foreground text-sm">No reports yet.</p>
          ) : (
            <ul className="grid gap-2 text-sm">
              {reports.map((report) => (
                <li key={report.id} className="flex flex-wrap items-center gap-3">
                  <a
                    className="text-primary font-semibold underline"
                    href={reportDownloadUrl(report.id)}
                  >
                    Download report ({Math.max(1, Math.round(report.size_bytes / 1024))} KB)
                  </a>
                  <span className="text-muted-foreground">
                    {new Date(report.created_at).toLocaleString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

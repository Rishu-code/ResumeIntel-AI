"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Badge,
  EmptyState,
  ErrorState,
  Progress,
  Skeleton,
} from "@/components/ui/feedback-primitives";
import {
  ActivityBars,
  CATEGORY_LABELS,
  ScoreHistoryLine,
  SeverityDonut,
} from "@/features/analysis/analysis-charts";
import { analysisApi } from "@/services/analysis-api";
import type { DashboardAnalytics, DashboardOverview } from "@/types/analysis";

interface Data {
  overview: DashboardOverview;
  analytics: DashboardAnalytics;
}

function formatDate(iso: string): string {
  return new Date(iso).toLocaleDateString();
}

/** Dashboard overview. Every number comes from the API, which reads stored rows for this user. */
export function DashboardOverviewView() {
  const [data, setData] = useState<Data | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    Promise.all([analysisApi.overview(), analysisApi.analytics()])
      .then(([overview, analytics]) => {
        if (active) {
          setData({ overview, analytics });
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (active)
          setError(err instanceof Error ? err.message : "The dashboard could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [reloadTick]);

  if (error) {
    return <ErrorState description={error} onRetry={() => setReloadTick((t) => t + 1)} />;
  }
  if (!data) {
    return (
      <div role="status" aria-label="Loading dashboard" className="grid gap-4">
        <Skeleton className="h-24" />
        <Skeleton className="h-72" />
        <Skeleton className="h-72" />
      </div>
    );
  }

  const { overview, analytics } = data;
  if (overview.resume_count === 0) {
    return (
      <EmptyState
        title="No resumes yet"
        description="Upload a resume to see your score, issues and improvement history here."
        action={{ label: "Upload a resume", href: "/dashboard/resumes" }}
      />
    );
  }

  const history = analytics.score_history.map((h) => ({
    label: formatDate(h.created_at),
    overall: h.overall,
  }));
  const categories = Object.entries(analytics.category_averages);

  return (
    <div className="grid gap-6">
      <section aria-label="Summary" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Resumes" value={overview.resume_count} />
        <Stat label="Completed analyses" value={overview.analysis_count} />
        <Stat
          label="Average overall score"
          value={overview.average_overall === null ? "n/a" : `${overview.average_overall} / 100`}
          hint="Latest analysis of each resume"
        />
        <Stat
          label="Open critical or high-priority issues"
          value={overview.open_critical_high_issues}
        />
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Score history</CardTitle>
            <CardDescription>
              Overall score for each completed analysis, oldest first.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {history.length === 0 ? (
              <p className="text-muted-foreground text-sm">Run an analysis to start the history.</p>
            ) : (
              <ScoreHistoryLine points={history} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Open issues by severity</CardTitle>
            <CardDescription>Counts across the latest analysis of each resume.</CardDescription>
          </CardHeader>
          <CardContent>
            <SeverityDonut counts={analytics.severity_distribution} />
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Category averages</CardTitle>
            <CardDescription>Average category score across the latest analyses.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-4">
            {categories.length === 0 ? (
              <p className="text-muted-foreground text-sm">No category scores yet.</p>
            ) : (
              categories.map(([key, value]) => (
                <Progress
                  key={key}
                  label={CATEGORY_LABELS[key] ?? key}
                  value={value}
                  tone={value >= 70 ? "success" : value >= 50 ? "warning" : "error"}
                />
              ))
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Analyses in the last 30 days</CardTitle>
            <CardDescription>Reports generated so far: {overview.report_count}.</CardDescription>
          </CardHeader>
          <CardContent>
            <ActivityBars days={analytics.activity_by_day} />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Your resumes</CardTitle>
            <CardDescription>Latest overall score for each resume.</CardDescription>
          </CardHeader>
          <CardContent>
            {overview.resumes.length === 0 ? (
              <p className="text-muted-foreground text-sm">No resume has been analysed yet.</p>
            ) : (
              <ul className="grid gap-3">
                {overview.resumes.map((r) => (
                  <li key={r.resume_id} className="flex items-center justify-between gap-3">
                    <Link
                      href={`/dashboard/resumes/${r.resume_id}` as never}
                      className="text-primary font-semibold underline"
                    >
                      {r.title}
                    </Link>
                    <Badge tone="primary">{r.overall} / 100</Badge>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Recent analyses</CardTitle>
            <CardDescription>Newest first.</CardDescription>
          </CardHeader>
          <CardContent>
            {overview.recent_analyses.length === 0 ? (
              <p className="text-muted-foreground text-sm">No analyses yet.</p>
            ) : (
              <ul className="grid gap-2 text-sm">
                {overview.recent_analyses.map((a) => (
                  <li key={a.analysis_id} className="flex justify-between gap-3">
                    <span>
                      {a.title} · {formatDate(a.created_at)}
                    </span>
                    <span className="font-semibold">{a.overall} / 100</span>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <div>
        <Button type="button" variant="outline" onClick={() => setReloadTick((t) => t + 1)}>
          Refresh
        </Button>
      </div>
    </div>
  );
}

function Stat({ label, value, hint }: { label: string; value: number | string; hint?: string }) {
  return (
    <Card>
      <CardContent className="grid gap-1 p-5">
        <span className="text-muted-foreground text-sm">{label}</span>
        <span className="text-2xl font-bold tracking-tight">{value}</span>
        {hint ? <span className="text-muted-foreground text-xs">{hint}</span> : null}
      </CardContent>
    </Card>
  );
}

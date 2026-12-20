"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { SEVERITY_LABELS } from "@/features/analysis/issue-list";
import { analysisApi } from "@/services/analysis-api";
import { resumesApi } from "@/services/resumes-api";
import type { HeatmapResponse, HeatmapStatus } from "@/types/analysis";
import type { VersionSummary } from "@/types/resumes";

const STATUS_LABEL: Record<HeatmapStatus, string> = {
  high_priority: "High priority",
  needs_improvement: "Needs improvement",
  optimization: "Optimisation",
  strong: "Strong",
  neutral: "No highlight",
};

const STATUS_STYLE: Record<HeatmapStatus, string> = {
  high_priority: "border-l-red-600 bg-red-50 text-red-950",
  needs_improvement: "border-l-yellow-500 bg-yellow-50 text-yellow-950",
  optimization: "border-l-blue-600 bg-blue-50 text-blue-950",
  strong: "border-l-green-600 bg-green-50 text-green-950",
  neutral: "border-l-transparent",
};

/**
 * Line-level heatmap. Colour is never the only signal: each highlighted line carries its status
 * as text, and the detail panel repeats it. Text alternatives are used because coordinates are not
 * stored for every upload.
 */
export function ResumeHeatmap({ resumeId }: { resumeId: string }) {
  const [versions, setVersions] = useState<VersionSummary[]>([]);
  const [versionId, setVersionId] = useState<string>("");
  const [data, setData] = useState<HeatmapResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [onlyHighlighted, setOnlyHighlighted] = useState(false);
  const [selected, setSelected] = useState<number | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    resumesApi
      .versions(resumeId)
      .then((list) => {
        if (active) setVersions(list);
      })
      .catch(() => {
        if (active) setVersions([]);
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  useEffect(() => {
    let active = true;
    analysisApi
      .heatmap(resumeId, versionId || undefined)
      .then((heatmap) => {
        if (active) {
          setData(heatmap);
          setError(null);
        }
      })
      .catch((err: unknown) => {
        if (active)
          setError(err instanceof Error ? err.message : "The heatmap could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [resumeId, versionId, reloadTick]);

  if (error) {
    return <ErrorState description={error} onRetry={() => setReloadTick((t) => t + 1)} />;
  }
  if (!data) {
    return <Skeleton className="h-72" />;
  }

  const shown = data.lines.filter((l) => !onlyHighlighted || l.status !== "neutral");
  const chosen = data.lines.find((l) => l.line === selected) ?? null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Resume heatmap</CardTitle>
        <CardDescription>
          Each line is marked by the worst open issue on it. Select a highlighted line to see why.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-5">
        <div className="flex flex-wrap items-end gap-4 text-sm">
          <label className="grid gap-1">
            <span className="text-muted-foreground">Version</span>
            <select
              aria-label="Resume version"
              value={versionId || data.version_id}
              onChange={(event) => {
                setSelected(null);
                setVersionId(event.target.value);
              }}
              className="border-border bg-card rounded-md border px-2 py-1"
            >
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  Version {v.version_number}
                </option>
              ))}
            </select>
          </label>
          <label className="flex items-center gap-2">
            <input
              type="checkbox"
              checked={onlyHighlighted}
              onChange={(event) => setOnlyHighlighted(event.target.checked)}
            />
            Show highlighted lines only
          </label>
        </div>

        <ul className="grid gap-1 text-xs" aria-label="Heatmap legend">
          {(Object.keys(data.legend) as HeatmapStatus[]).map((status) => (
            <li key={status} className="flex items-center gap-2">
              <span
                className={`inline-block h-3 w-3 rounded-sm border ${STATUS_STYLE[status]}`}
                aria-hidden="true"
              />
              {data.legend[status]} ({data.counts[status]} lines)
            </li>
          ))}
        </ul>

        {data.analysis_required ? (
          <EmptyState
            title="No highlights yet"
            description="Run an analysis on this resume to colour its lines by issue."
          />
        ) : null}

        <ol className="grid gap-1 font-mono text-sm" aria-label="Resume lines">
          {shown.map((line) => {
            const highlighted = line.status !== "neutral";
            const content = (
              <>
                <span className="text-muted-foreground mr-2 select-none">{line.line}</span>
                {line.text}
                {highlighted ? (
                  <span className="ml-2 rounded bg-white/70 px-1 text-xs font-semibold not-italic">
                    {STATUS_LABEL[line.status]}
                  </span>
                ) : null}
              </>
            );
            return (
              <li key={line.line} className={`border-l-4 px-2 py-1 ${STATUS_STYLE[line.status]}`}>
                {highlighted ? (
                  <button
                    type="button"
                    aria-pressed={selected === line.line}
                    onClick={() => setSelected(selected === line.line ? null : line.line)}
                    className="w-full cursor-pointer text-left"
                  >
                    {content}
                  </button>
                ) : (
                  content
                )}
              </li>
            );
          })}
        </ol>

        {chosen ? (
          <section
            aria-label="Line details"
            className="border-border grid gap-3 rounded-lg border p-4"
          >
            <p className="text-sm">
              <span className="font-semibold">Original text: </span>
              {chosen.text}
            </p>
            <p className="text-sm">
              <span className="font-semibold">Status: </span>
              {STATUS_LABEL[chosen.status]}
            </p>
            {chosen.issue_ids.length === 0 ? (
              <p className="text-muted-foreground text-sm">No open issue on this line.</p>
            ) : (
              chosen.issue_ids.map((id) => {
                const issue = data.issues[id];
                if (!issue) return null;
                return (
                  <div key={id} className="grid gap-1 text-sm">
                    <p>
                      <span className="font-semibold">{id}: </span>
                      {issue.message}
                    </p>
                    <p>Severity: {SEVERITY_LABELS[issue.severity]}</p>
                    <p>Explanation: {issue.explanation}</p>
                    <p>
                      Suggested improvement: {issue.suggestion} No rewrite is generated
                      automatically; edit the line yourself.
                    </p>
                    <p>Estimated score impact: −{Number(issue.score_impact).toFixed(2)} points</p>
                  </div>
                );
              })
            )}
          </section>
        ) : null}
      </CardContent>
    </Card>
  );
}

"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { analysisApi } from "@/services/analysis-api";
import { resumesApi } from "@/services/resumes-api";
import type { CompareResponse } from "@/types/analysis";
import type { VersionSummary } from "@/types/resumes";

/** Side-by-side diff of two versions. Added, removed and changed lines use text labels as well as colour. */
export function VersionCompare({ resumeId }: { resumeId: string }) {
  const [versions, setVersions] = useState<VersionSummary[] | null>(null);
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [data, setData] = useState<CompareResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    resumesApi
      .versions(resumeId)
      .then((list) => {
        if (!active) return;
        const sorted = [...list].sort((x, y) => x.version_number - y.version_number);
        setVersions(list);
        setFrom(sorted[sorted.length - 2]?.id ?? "");
        setTo(sorted[sorted.length - 1]?.id ?? "");
      })
      .catch((err: unknown) => {
        if (active) setError(err instanceof Error ? err.message : "Versions could not be loaded.");
      });
    return () => {
      active = false;
    };
  }, [resumeId, reloadTick]);

  useEffect(() => {
    if (!from || !to || from === to) return;
    let active = true;
    analysisApi
      .compare(resumeId, from, to)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err: unknown) => {
        if (active)
          setError(err instanceof Error ? err.message : "The versions could not be compared.");
      });
    return () => {
      active = false;
    };
  }, [resumeId, from, to]);

  if (error) return <ErrorState description={error} onRetry={() => setReloadTick((t) => t + 1)} />;
  if (!versions) return <Skeleton className="h-48" />;
  if (versions.length < 2) {
    return (
      <EmptyState
        title="Nothing to compare yet"
        description="Save a second version of this resume to compare changes between versions."
      />
    );
  }

  const ordered = [...versions].sort((a, b) => a.version_number - b.version_number);
  const fromId = from;
  const toId = to;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Compare versions</CardTitle>
        <CardDescription>Lines removed, added or changed between the two versions.</CardDescription>
      </CardHeader>
      <CardContent className="grid gap-5">
        <div className="flex flex-wrap gap-4 text-sm">
          <label className="grid gap-1">
            <span className="text-muted-foreground">From</span>
            <select
              aria-label="Compare from version"
              value={fromId}
              onChange={(e) => setFrom(e.target.value)}
              className="border-border bg-card rounded-md border px-2 py-1"
            >
              {ordered.map((v) => (
                <option key={v.id} value={v.id}>
                  Version {v.version_number}
                </option>
              ))}
            </select>
          </label>
          <label className="grid gap-1">
            <span className="text-muted-foreground">To</span>
            <select
              aria-label="Compare to version"
              value={toId}
              onChange={(e) => setTo(e.target.value)}
              className="border-border bg-card rounded-md border px-2 py-1"
            >
              {ordered.map((v) => (
                <option key={v.id} value={v.id}>
                  Version {v.version_number}
                </option>
              ))}
            </select>
          </label>
        </div>

        {from && to && from === to ? (
          <p className="text-muted-foreground text-sm">Choose two different versions.</p>
        ) : null}

        {data ? (
          <>
            <div className="grid gap-3 text-sm sm:grid-cols-3">
              <p>Added lines: {data.counts.added}</p>
              <p>Removed lines: {data.counts.removed}</p>
              <p>Changed lines: {data.counts.modified}</p>
            </div>
            <div className="grid gap-2 text-sm sm:grid-cols-2">
              <p>
                <span className="font-semibold">Version {data.from_number} overall: </span>
                {data.scores.from ? `${data.scores.from.overall} / 100` : "not analysed"}
              </p>
              <p>
                <span className="font-semibold">Version {data.to_number} overall: </span>
                {data.scores.to ? `${data.scores.to.overall} / 100` : "not analysed"}
              </p>
            </div>

            <div
              role="table"
              aria-label="Side by side comparison"
              className="grid gap-1 font-mono text-sm"
            >
              <div role="row" className="grid grid-cols-2 gap-2 font-sans font-semibold">
                <span role="columnheader">Version {data.from_number}</span>
                <span role="columnheader">Version {data.to_number}</span>
              </div>
              {data.operations.map((op, index) => (
                <div key={index} role="row" className="grid grid-cols-2 gap-2">
                  <div
                    role="cell"
                    className={
                      op.type === "removed" || op.type === "modified"
                        ? "rounded bg-red-50 px-2 py-1 text-red-950"
                        : "px-2 py-1"
                    }
                  >
                    {op.type === "removed"
                      ? "Removed: "
                      : op.type === "modified"
                        ? "Changed: "
                        : ""}
                    {op.before.join(" / ")}
                  </div>
                  <div
                    role="cell"
                    className={
                      op.type === "added" || op.type === "modified"
                        ? "rounded bg-green-50 px-2 py-1 text-green-950"
                        : "px-2 py-1"
                    }
                  >
                    {op.type === "added" ? "Added: " : op.type === "modified" ? "Changed: " : ""}
                    {op.after.join(" / ")}
                  </div>
                </div>
              ))}
            </div>
          </>
        ) : (
          <Skeleton className="h-40" />
        )}
      </CardContent>
    </Card>
  );
}

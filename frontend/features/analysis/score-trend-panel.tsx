"use client";

import { useEffect, useState } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { errorMessage } from "@/lib/error-message";
import { trendApi } from "@/services/trend-api";
import type { TrendResponse } from "@/types/trend";

/** Overall score for the last 10 versions, oldest first. Gaps mark versions never analysed. */
export function ScoreTrendPanel({ resumeId }: { resumeId: string }) {
  const [data, setData] = useState<TrendResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    trendApi
      .trend(resumeId)
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load the score trend."));
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Score trend</CardTitle>
        <CardDescription>
          The overall score for your last 10 versions, oldest first. Versions without an analysis
          show no bar.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {error ? <ErrorState description={error} /> : null}
        {!error && !data ? <Skeleton className="h-40 w-full" /> : null}
        {data ? <TrendBody data={data} /> : null}
      </CardContent>
    </Card>
  );
}

function TrendBody({ data }: { data: TrendResponse }) {
  if (data.points.length === 0) {
    return <EmptyState title="No versions yet" description="Add a version to start a trend." />;
  }
  return (
    <>
      <ol className="flex flex-col gap-2" aria-label="Overall score by version">
        {data.points.map((point) => (
          <li key={point.version_id} className="flex items-center gap-3 text-sm">
            <span className="w-24 shrink-0">Version {point.version_number}</span>
            {point.overall === null ? (
              <span className="text-muted-foreground">Not analysed</span>
            ) : (
              <>
                <span
                  className="bg-primary h-3 rounded"
                  style={{ width: `${Math.max(point.overall, 1)}%` }}
                  aria-hidden="true"
                />
                <span className="font-semibold tabular-nums">{point.overall}</span>
              </>
            )}
          </li>
        ))}
      </ol>
      <p className="text-muted-foreground text-xs">{data.disclaimer}</p>
    </>
  );
}

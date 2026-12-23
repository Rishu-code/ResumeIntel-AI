"use client";

import { useEffect, useState } from "react";

import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { errorMessage } from "@/lib/error-message";
import { interviewPracticeApi } from "@/services/interview-practice-api";
import {
  DIMENSION_LABEL,
  INTERVIEW_TYPE_LABEL,
  type HistoryResponse,
} from "@/types/interview-practice";

/** Past practice interviews with simple analytics. Scores are practice estimates. */
export function PracticeHistory({
  refreshKey,
  onOpen,
}: {
  refreshKey: number;
  onOpen: (sessionId: string) => void;
}) {
  const [data, setData] = useState<HistoryResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    interviewPracticeApi
      .history()
      .then((result) => {
        if (active) setData(result);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Your history could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, [refreshKey]);

  if (error) return <ErrorState description={error} />;
  if (!data) return <Skeleton className="h-40 w-full" />;
  if (data.sessions.length === 0) {
    return (
      <EmptyState
        title="No practice interviews yet"
        description="Completed practice interviews and their trends will appear here."
      />
    );
  }

  const { analytics } = data;
  const dims = Object.entries(analytics.dimensions).filter(([, v]) => v !== null);
  const max = 10;

  return (
    <div className="flex flex-col gap-6">
      <section aria-labelledby="analytics-heading" className="flex flex-col gap-3">
        <h3 id="analytics-heading" className="text-sm font-semibold">
          Your performance
        </h3>
        <div className="flex flex-wrap gap-2 text-sm">
          <Badge tone="neutral">Completed: {analytics.completed_count}</Badge>
          <Badge tone="primary">
            Average:{" "}
            {analytics.average_score === null ? "not available" : `${analytics.average_score}/10`}
          </Badge>
        </div>
        {dims.length > 0 ? (
          <dl className="grid gap-2 sm:grid-cols-2">
            {dims.map(([name, value]) => (
              <div key={name} className="flex justify-between gap-3 text-sm">
                <dt>{DIMENSION_LABEL[name] ?? name}</dt>
                <dd className="font-medium">{Math.round((value ?? 0) * 100)}%</dd>
              </div>
            ))}
          </dl>
        ) : null}
        {analytics.trend.length > 1 ? (
          <div>
            <p className="text-sm font-medium">Trend, oldest to newest</p>
            <ol
              className="mt-2 flex flex-col gap-1"
              aria-label="Average score per completed interview"
            >
              {analytics.trend.map((value, index) => (
                <li key={index} className="flex items-center gap-2 text-xs">
                  <span className="w-16 tabular-nums">Interview {index + 1}</span>
                  <span
                    className="bg-primary/70 h-2 rounded"
                    style={{ width: `${Math.max(4, (value / max) * 100)}%` }}
                    aria-hidden="true"
                  />
                  <span className="tabular-nums">{value}/10</span>
                </li>
              ))}
            </ol>
          </div>
        ) : null}
      </section>

      <div className="overflow-x-auto">
        <table className="w-full text-left text-sm">
          <thead className="text-muted-foreground text-xs uppercase">
            <tr>
              <th scope="col" className="py-2 pr-3">
                Role
              </th>
              <th scope="col" className="py-2 pr-3">
                Type
              </th>
              <th scope="col" className="py-2 pr-3">
                Status
              </th>
              <th scope="col" className="py-2 pr-3">
                Average
              </th>
              <th scope="col" className="py-2">
                Open
              </th>
            </tr>
          </thead>
          <tbody>
            {data.sessions.map((row) => (
              <tr key={row.id} className="border-border border-t">
                <td className="py-2 pr-3">{row.role_title}</td>
                <td className="py-2 pr-3">{INTERVIEW_TYPE_LABEL[row.interview_type]}</td>
                <td className="py-2 pr-3">
                  {row.transcript_deleted ? "Transcript deleted" : row.status.replace("_", " ")}
                </td>
                <td className="py-2 pr-3 tabular-nums">
                  {row.average_score === null ? "—" : `${row.average_score}/10`}
                </td>
                <td className="py-2">
                  {row.transcript_deleted ? (
                    <span className="text-muted-foreground">Not available</span>
                  ) : (
                    <button
                      type="button"
                      className="text-primary font-medium underline"
                      onClick={() => onOpen(row.id)}
                    >
                      View feedback<span className="sr-only"> for {row.role_title}</span>
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="text-muted-foreground text-xs">{data.disclaimer}</p>
    </div>
  );
}

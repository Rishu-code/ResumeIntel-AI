"use client";

import { useEffect, useState } from "react";

import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { MatchView } from "@/features/jobs/match-view";
import { jobsApi } from "@/services/jobs-api";
import { ApiError } from "@/types/api";
import type { JobMatch } from "@/types/jobs";

export function MatchDetail({ matchId }: { matchId: string }) {
  const [match, setMatch] = useState<JobMatch | null>(null);
  const [error, setError] = useState<ApiError | Error | null>(null);
  const [notFound, setNotFound] = useState(false);

  useEffect(() => {
    let active = true;
    jobsApi
      .matchDetail(matchId)
      .then((data) => {
        if (active) setMatch(data);
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          setNotFound(true);
        } else {
          setError(err instanceof Error ? err : new Error("Could not load this match."));
        }
      });
    return () => {
      active = false;
    };
  }, [matchId]);

  if (notFound) {
    return (
      <EmptyState
        title="Match not found"
        description="This match does not exist or is not yours."
        action={{ label: "Back to job matches", href: "/dashboard/jobs" }}
      />
    );
  }
  if (error) {
    return <ErrorState description={error.message} />;
  }
  if (!match) {
    return <Skeleton className="h-64 w-full" />;
  }
  return <MatchView match={match} />;
}

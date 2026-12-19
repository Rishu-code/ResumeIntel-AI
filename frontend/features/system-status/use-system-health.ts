"use client";

import { useQuery } from "@tanstack/react-query";

import { healthService } from "@/services/health-service";

export const systemHealthKeys = {
  all: ["system-health"] as const,
  live: () => [...systemHealthKeys.all, "live"] as const,
  ready: () => [...systemHealthKeys.all, "ready"] as const,
};

/** Polls liveness and readiness. Readiness returns HTTP 503 when a dependency is down. */
export function useSystemHealth() {
  const live = useQuery({
    queryKey: systemHealthKeys.live(),
    queryFn: healthService.live,
    refetchInterval: 15_000,
    retry: 1,
  });

  const ready = useQuery({
    queryKey: systemHealthKeys.ready(),
    queryFn: healthService.ready,
    refetchInterval: 15_000,
    retry: 1,
  });

  return { live, ready };
}

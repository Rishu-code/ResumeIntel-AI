"use client";

import { Activity, CheckCircle2, CircleAlert } from "lucide-react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { cn } from "@/lib/utils";

import { useSystemHealth } from "./use-system-health";

type Tone = "ok" | "error" | "pending";

function Badge({ tone, label }: { tone: Tone; label: string }) {
  const styles: Record<Tone, string> = {
    ok: "bg-emerald-100 text-emerald-800",
    error: "bg-red-100 text-red-800",
    pending: "bg-neutral-200 text-neutral-700",
  };
  const Icon = tone === "ok" ? CheckCircle2 : tone === "error" ? CircleAlert : Activity;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-medium",
        styles[tone],
      )}
    >
      <Icon className="size-3.5" aria-hidden="true" />
      {label}
    </span>
  );
}

export function SystemStatusCard() {
  const { live, ready } = useSystemHealth();

  const liveTone: Tone = live.isPending ? "pending" : live.isSuccess ? "ok" : "error";
  const readyTone: Tone = ready.isPending
    ? "pending"
    : ready.isSuccess && ready.data.status === "ok"
      ? "ok"
      : "error";

  return (
    <Card>
      <CardHeader>
        <CardTitle>Backend status</CardTitle>
        <CardDescription>Live polling of the Django API health endpoints.</CardDescription>
      </CardHeader>
      <CardContent className="space-y-3 text-sm">
        <div className="flex items-center justify-between">
          <span>API process (liveness)</span>
          <Badge
            tone={liveTone}
            label={live.isSuccess ? "Running" : live.isPending ? "Checking" : "Unreachable"}
          />
        </div>
        <div className="flex items-center justify-between">
          <span>Dependencies (readiness)</span>
          <Badge
            tone={readyTone}
            label={
              ready.isSuccess
                ? ready.data.status === "ok"
                  ? "Ready"
                  : "Degraded"
                : ready.isPending
                  ? "Checking"
                  : "Unreachable"
            }
          />
        </div>
        {ready.isSuccess ? (
          <ul className="text-muted-foreground list-disc space-y-1 pl-5">
            <li>
              PostgreSQL:{" "}
              {ready.data.checks.database.status === "ok"
                ? `ok (${ready.data.checks.database.latency_ms} ms)`
                : `error: ${ready.data.checks.database.error}`}
            </li>
            <li>
              Redis:{" "}
              {ready.data.checks.redis.status === "ok"
                ? `ok (${ready.data.checks.redis.latency_ms} ms)`
                : `error: ${ready.data.checks.redis.error}`}
            </li>
          </ul>
        ) : null}
      </CardContent>
    </Card>
  );
}

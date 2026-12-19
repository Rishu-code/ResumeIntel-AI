"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Badge } from "@/components/ui/feedback-primitives";
import { Button } from "@/components/ui/button";
import { STATUS_LABELS, resumeErrorMessage } from "@/features/resumes/labels";
import { resumesApi } from "@/services/resumes-api";
import type { ResumeSummary } from "@/types/resumes";

const STATUS_TONE = {
  queued: "neutral",
  running: "primary",
  succeeded: "success",
  failed: "error",
} as const;

function formatDate(value: string): string {
  return new Date(value).toLocaleDateString(undefined, {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

/** The user's resumes, newest first, with parse status and a two-step delete. */
export function ResumeList({ refreshKey = 0 }: { refreshKey?: number }) {
  const [items, setItems] = useState<ResumeSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [pendingDelete, setPendingDelete] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);

  useEffect(() => {
    let active = true;
    resumesApi
      .list()
      .then((rows) => {
        if (!active) return;
        setItems(rows);
        setError(null);
      })
      .catch((caught: unknown) => {
        if (active) setError(resumeErrorMessage(caught));
      });
    return () => {
      active = false;
    };
  }, [refreshKey, reloadTick]);

  async function remove(id: string) {
    setBusyId(id);
    try {
      await resumesApi.remove(id);
      setPendingDelete(null);
      setReloadTick((tick) => tick + 1);
    } catch (caught) {
      setError(resumeErrorMessage(caught));
    } finally {
      setBusyId(null);
    }
  }

  if (error) {
    return (
      <p role="alert" className="text-error-text text-sm">
        {error}
      </p>
    );
  }
  if (items === null) {
    return <p className="text-muted-foreground text-sm">Loading your resumes…</p>;
  }
  if (items.length === 0) {
    return <p className="text-muted-foreground text-sm">No resumes yet. Upload one to start.</p>;
  }

  return (
    <ul className="divide-border grid divide-y rounded-xl border" aria-label="Your resumes">
      {items.map((resume) => {
        const job = resume.latest_parse_job;
        return (
          <li key={resume.id} className="flex flex-wrap items-center justify-between gap-3 p-4">
            <div className="min-w-0">
              <Link
                href={`/dashboard/resumes/${resume.id}`}
                className="text-primary font-semibold underline underline-offset-4"
              >
                {resume.title}
              </Link>
              <p className="text-muted-foreground text-xs">
                {resume.source_file ? `${resume.source_file.original_name} · ` : ""}
                Added {formatDate(resume.created_at)}
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              {job ? (
                <Badge tone={STATUS_TONE[job.status]}>{STATUS_LABELS[job.status]}</Badge>
              ) : (
                <Badge>No parse yet</Badge>
              )}
              {pendingDelete === resume.id ? (
                <>
                  <Button
                    variant="danger"
                    size="sm"
                    loading={busyId === resume.id}
                    onClick={() => remove(resume.id)}
                  >
                    Confirm delete
                  </Button>
                  <Button variant="ghost" size="sm" onClick={() => setPendingDelete(null)}>
                    Cancel
                  </Button>
                </>
              ) : (
                <Button variant="outline" size="sm" onClick={() => setPendingDelete(resume.id)}>
                  Delete
                </Button>
              )}
            </div>
          </li>
        );
      })}
    </ul>
  );
}

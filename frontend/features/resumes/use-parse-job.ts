"use client";

import { useEffect, useRef, useState } from "react";

import { isTerminal } from "@/features/resumes/labels";
import { resumesApi } from "@/services/resumes-api";
import type { ParseJob } from "@/types/resumes";

export const POLL_INTERVAL_MS = 1500;

/**
 * Polls a parse job until it succeeds or fails. The status comes from the server, so a page reload
 * resumes the same job. Returns the latest job, or the initial value before the first answer.
 * `onSettled` runs once, when the job reaches a final state.
 */
export function useParseJob(
  jobId: string | null,
  initial: ParseJob | null = null,
  onSettled?: (job: ParseJob) => void,
): ParseJob | null {
  const [job, setJob] = useState<ParseJob | null>(initial);
  // Kept in a ref so a new callback on each render does not restart polling.
  const settledRef = useRef(onSettled);
  useEffect(() => {
    settledRef.current = onSettled;
  }, [onSettled]);

  useEffect(() => {
    if (!jobId) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout> | undefined;

    const tick = async () => {
      try {
        const next = await resumesApi.job(jobId);
        if (!active) return;
        setJob(next);
        if (isTerminal(next.status)) {
          settledRef.current?.(next);
        } else {
          timer = setTimeout(tick, POLL_INTERVAL_MS);
        }
      } catch {
        // A failed request stops polling and keeps the last known state. The page does not loop
        // on errors; a reload or a new action starts polling again.
      }
    };

    void tick();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [jobId]);

  return job;
}

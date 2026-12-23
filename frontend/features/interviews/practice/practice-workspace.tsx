"use client";

import { useEffect, useState, useSyncExternalStore } from "react";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/feedback-primitives";
import { PracticeHistory } from "@/features/interviews/practice/practice-history";
import { PracticeReport } from "@/features/interviews/practice/practice-report";
import { PracticeSession } from "@/features/interviews/practice/practice-session";
import { PracticeSetup } from "@/features/interviews/practice/practice-setup";
import { ApiError } from "@/types/api";
import { interviewPracticeApi } from "@/services/interview-practice-api";
import type { PracticeState } from "@/types/interview-practice";

/**
 * Only the id of the interview in progress is kept in the browser. The server holds the state, so
 * a reload resumes the same question.
 */
const ACTIVE_KEY = "resumeintel.practice.session";
const CHANGE_EVENT = "resumeintel:practice-session";

type View =
  | { kind: "setup"; notice?: string }
  | { kind: "session"; state: PracticeState }
  | { kind: "report"; sessionId: string };

function readActiveId(): string | null {
  try {
    return window.localStorage.getItem(ACTIVE_KEY);
  } catch {
    return null;
  }
}

function writeActiveId(id: string | null): void {
  try {
    if (id) window.localStorage.setItem(ACTIVE_KEY, id);
    else window.localStorage.removeItem(ACTIVE_KEY);
  } catch {
    // Storage can be blocked. The interview still works; it just cannot resume after a reload.
  }
  window.dispatchEvent(new Event(CHANGE_EVENT));
}

function subscribeToActiveId(onChange: () => void): () => void {
  window.addEventListener(CHANGE_EVENT, onChange);
  window.addEventListener("storage", onChange);
  return () => {
    window.removeEventListener(CHANGE_EVENT, onChange);
    window.removeEventListener("storage", onChange);
  };
}

/** Practice interview page: setup, a live interview, the feedback report and history. */
export function PracticeWorkspace() {
  const storedId = useSyncExternalStore(subscribeToActiveId, readActiveId, () => null);
  // What the user chose on this page. It takes priority over the restored view.
  const [choice, setChoice] = useState<View | null>(null);
  // What the page restored from the server for the stored id.
  const [restored, setRestored] = useState<{ id: string; view: View } | null>(null);
  const [historyKey, setHistoryKey] = useState(0);

  useEffect(() => {
    if (!storedId || choice) return undefined;
    let active = true;
    interviewPracticeApi
      .state(storedId)
      .then((state) => {
        if (!active) return;
        const view: View =
          state.status === "in_progress"
            ? { kind: "session", state }
            : { kind: "report", sessionId: state.id };
        setRestored({ id: storedId, view });
      })
      .catch((err: unknown) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 404) {
          writeActiveId(null);
          setRestored({ id: storedId, view: { kind: "setup" } });
          return;
        }
        setRestored({
          id: storedId,
          view: {
            kind: "setup",
            notice: "We could not restore your last interview. You can start a new one.",
          },
        });
      });
    return () => {
      active = false;
    };
  }, [storedId, choice]);

  let view: View | null;
  if (choice) view = choice;
  else if (!storedId) view = { kind: "setup" };
  else if (restored && restored.id === storedId) view = restored.view;
  else view = null;

  function started(state: PracticeState) {
    writeActiveId(state.id);
    setChoice({ kind: "session", state });
  }

  function leave() {
    setHistoryKey((key) => key + 1);
    setChoice({ kind: "setup" });
  }

  function finished(sessionId: string) {
    setHistoryKey((key) => key + 1);
    setChoice({ kind: "report", sessionId });
  }

  function startNew() {
    writeActiveId(null);
    setChoice({ kind: "setup" });
  }

  if (!view) return <Skeleton className="h-64 w-full" />;

  if (view.kind === "session") {
    return (
      <Card>
        <CardHeader>
          <CardTitle>{view.state.role_title}</CardTitle>
          <CardDescription>
            Answer one question at a time. Feedback is a practice estimate from fixed rules.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <PracticeSession
            key={view.state.id}
            state={view.state}
            onState={(state) => writeActiveId(state.status === "in_progress" ? state.id : null)}
            onFinished={() => finished(view.state.id)}
            onLeave={leave}
          />
        </CardContent>
      </Card>
    );
  }

  if (view.kind === "report") {
    return (
      <Card>
        <CardContent className="pt-6">
          <PracticeReport key={view.sessionId} sessionId={view.sessionId} onStartNew={startNew} />
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>New practice interview</CardTitle>
          <CardDescription>
            Questions come from the job, your resume and fixed banks. Nothing about you is invented.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {view.notice ? (
            <p role="status" className="text-muted-foreground mb-4 text-sm">
              {view.notice}
            </p>
          ) : null}
          <PracticeSetup onStarted={started} />
        </CardContent>
      </Card>
      <Card>
        <CardHeader>
          <CardTitle>History</CardTitle>
          <CardDescription>
            Completed practice interviews and how your answers changed.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <PracticeHistory
            refreshKey={historyKey}
            onOpen={(sessionId) => setChoice({ kind: "report", sessionId })}
          />
        </CardContent>
      </Card>
    </div>
  );
}

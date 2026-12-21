"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input, Select } from "@/components/ui/form";
import { JobPicker } from "@/features/shared/pickers";
import { SessionDetail } from "@/features/interviews/session-detail";
import { errorMessage } from "@/lib/error-message";
import { interviewsApi } from "@/services/interviews-api";
import type { InterviewDifficulty, InterviewSession, InterviewStatus } from "@/types/interviews";

const STATUS_LABEL: Record<InterviewStatus, string> = {
  planned: "Planned",
  in_progress: "In progress",
  completed: "Completed",
};

const STATUS_TONE: Record<InterviewStatus, "neutral" | "primary" | "success"> = {
  planned: "neutral",
  in_progress: "primary",
  completed: "success",
};

/** Mock interview sessions. A session is a set of generated questions you answer in turn. */
export function InterviewWorkspace() {
  const [sessions, setSessions] = useState<InterviewSession[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    interviewsApi
      .sessions()
      .then((list) => {
        if (active) setSessions(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load your interview sessions."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <ErrorState description={error} />;
  if (!sessions) return <Skeleton className="h-64 w-full" />;

  const selected = sessions.find((s) => s.id === selectedId) ?? sessions[0] ?? null;

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>New mock interview</CardTitle>
          <CardDescription>
            Questions are built from the role, the job and your resume. Answers are scored by a
            fixed rubric. The score is a practice estimate, not an assessment of you.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <CreateSession
            onCreated={(session) => {
              setSessions((current) => [session, ...(current ?? [])]);
              setSelectedId(session.id);
            }}
          />
        </CardContent>
      </Card>

      {sessions.length === 0 ? (
        <EmptyState
          title="No interview sessions yet"
          description="Create a session above to practise with questions built from your resume."
        />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Your sessions</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-6">
            <Field id="session-select" label="Session">
              {(props) => (
                <Select
                  {...props}
                  value={selected?.id ?? ""}
                  onChange={(e) => setSelectedId(e.target.value)}
                >
                  {sessions.map((session) => (
                    <option key={session.id} value={session.id}>
                      {session.role_title} ({STATUS_LABEL[session.status]})
                    </option>
                  ))}
                </Select>
              )}
            </Field>
            {selected ? (
              <>
                <div className="flex flex-wrap gap-2 text-sm">
                  <Badge tone={STATUS_TONE[selected.status]}>{STATUS_LABEL[selected.status]}</Badge>
                  <Badge tone="neutral">Difficulty: {selected.difficulty}</Badge>
                  <Badge tone="neutral">{selected.question_count} question(s)</Badge>
                </div>
                <SessionDetail
                  key={selected.id}
                  session={selected}
                  onSessionChanged={(updated) =>
                    setSessions((current) =>
                      (current ?? []).map((s) => (s.id === updated.id ? updated : s)),
                    )
                  }
                />
              </>
            ) : null}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function CreateSession({ onCreated }: { onCreated: (session: InterviewSession) => void }) {
  const [roleTitle, setRoleTitle] = useState("");
  const [difficulty, setDifficulty] = useState<InterviewDifficulty>("medium");
  const [jobId, setJobId] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const session = await interviewsApi.createSession({
        role_title: roleTitle.trim(),
        difficulty,
        job: jobId || null,
      });
      onCreated(session);
      setRoleTitle("");
    } catch (err: unknown) {
      setError(errorMessage(err, "The session could not be created."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
      <div className="grid gap-4 sm:grid-cols-3">
        <Field id="session-role" label="Role title">
          {(props) => (
            <Input
              {...props}
              value={roleTitle}
              maxLength={200}
              onChange={(e) => setRoleTitle(e.target.value)}
            />
          )}
        </Field>
        <Field id="session-difficulty" label="Difficulty">
          {(props) => (
            <Select
              {...props}
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value as InterviewDifficulty)}
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </Select>
          )}
        </Field>
        <JobPicker id="session-job" label="Job (optional)" value={jobId} onChange={setJobId} />
      </div>
      {error ? <ErrorState description={error} /> : null}
      <div>
        <Button type="submit" loading={saving} disabled={!roleTitle.trim()}>
          Create session
        </Button>
      </div>
    </form>
  );
}

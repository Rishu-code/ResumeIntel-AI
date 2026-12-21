"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Badge,
  EmptyState,
  ErrorState,
  Progress,
  Skeleton,
} from "@/components/ui/feedback-primitives";
import { Field, Input, Select } from "@/components/ui/form";
import { JobPicker, VersionPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { careerApi } from "@/services/career-api";
import type { GoalProgress, ImprovementGoal } from "@/types/career";

/**
 * Improvement goals track a resume across several versions. Progress needs three recorded cycles
 * before the change is shown, so each cycle is one resume version you have saved.
 */
export function GoalsPanel() {
  const [goals, setGoals] = useState<ImprovementGoal[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    careerApi
      .goals()
      .then((list) => {
        if (active) setGoals(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load your goals."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <ErrorState description={error} />;
  if (!goals) return <Skeleton className="h-64 w-full" />;

  const selected = goals.find((g) => g.id === selectedId) ?? goals[0] ?? null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Improvement goals</CardTitle>
        <CardDescription>
          Record a resume version after each round of changes. Progress compares the first and
          latest versions once three cycles are recorded.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <CreateGoal
          onCreated={(goal) => {
            setGoals((current) => [goal, ...(current ?? [])]);
            setSelectedId(goal.id);
          }}
        />

        {goals.length === 0 ? (
          <EmptyState
            title="No goals yet"
            description="Create a goal above to track one resume over time."
          />
        ) : (
          <>
            <Field id="goal-select" label="Goal">
              {(props) => (
                <Select
                  {...props}
                  value={selected?.id ?? ""}
                  onChange={(e) => setSelectedId(e.target.value)}
                >
                  {goals.map((goal) => (
                    <option key={goal.id} value={goal.id}>
                      {goal.target_role}
                    </option>
                  ))}
                </Select>
              )}
            </Field>
            {selected ? <GoalDetail key={selected.id} goal={selected} /> : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function CreateGoal({ onCreated }: { onCreated: (goal: ImprovementGoal) => void }) {
  const [resumeId, setResumeId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [targetScore, setTargetScore] = useState("");
  const [jobId, setJobId] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const goal = await careerApi.createGoal({
        resume: resumeId,
        target_role: targetRole.trim(),
        target_score: targetScore === "" ? null : Number(targetScore),
        job: jobId || null,
      });
      onCreated(goal);
      setTargetRole("");
      setTargetScore("");
    } catch (err: unknown) {
      setError(errorMessage(err, "The goal could not be created."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
      <h3 className="text-sm font-semibold">New goal</h3>
      <VersionPicker
        id="goal-version"
        label="Starting version"
        value={versionId}
        onChange={setVersionId}
        resumeId={resumeId}
        onResumeChange={setResumeId}
      />
      <div className="grid gap-4 sm:grid-cols-3">
        <Field id="goal-role" label="Target role">
          {(props) => (
            <Input
              {...props}
              value={targetRole}
              maxLength={200}
              onChange={(e) => setTargetRole(e.target.value)}
            />
          )}
        </Field>
        <Field id="goal-score" label="Target score (optional)" hint="Between 0 and 100.">
          {(props) => (
            <Input
              {...props}
              type="number"
              min={0}
              max={100}
              value={targetScore}
              onChange={(e) => setTargetScore(e.target.value)}
            />
          )}
        </Field>
        <JobPicker id="goal-job" label="Job (optional)" value={jobId} onChange={setJobId} />
      </div>
      {error ? <ErrorState description={error} /> : null}
      <div>
        <Button
          type="submit"
          loading={saving}
          disabled={!resumeId || !versionId || !targetRole.trim()}
        >
          Create goal
        </Button>
      </div>
    </form>
  );
}

function GoalDetail({ goal }: { goal: ImprovementGoal }) {
  const [progress, setProgress] = useState<GoalProgress | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [resumeId, setResumeId] = useState(goal.resume);
  const [versionId, setVersionId] = useState("");
  const [recording, setRecording] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  async function reload() {
    try {
      setProgress(await careerApi.goalProgress(goal.id));
      setError(null);
    } catch (err: unknown) {
      setError(errorMessage(err, "Progress could not be loaded."));
    }
  }

  useEffect(() => {
    let active = true;
    careerApi
      .goalProgress(goal.id)
      .then((data) => {
        if (active) setProgress(data);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Progress could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, [goal.id]);

  async function record() {
    setRecording(true);
    setError(null);
    setMessage(null);
    try {
      await careerApi.recordCycle(goal.id, versionId);
      setMessage("Cycle recorded.");
      setVersionId("");
      await reload();
    } catch (err: unknown) {
      setError(errorMessage(err, "The cycle could not be recorded."));
    } finally {
      setRecording(false);
    }
  }

  if (error && !progress) return <ErrorState description={error} />;
  if (!progress) return <Skeleton className="h-40 w-full" />;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Badge tone="primary">
          {progress.cycles_recorded} of {progress.cycles_needed} cycles
        </Badge>
        {goal.target_score !== null ? (
          <Badge tone="neutral">Target {goal.target_score}</Badge>
        ) : null}
        {progress.status === "target_reached" ? <Badge tone="success">Target reached</Badge> : null}
      </div>

      <div className="flex flex-col gap-3">
        <VersionPicker
          id="cycle-version"
          label="Version to record"
          value={versionId}
          onChange={setVersionId}
          resumeId={resumeId}
          onResumeChange={setResumeId}
        />
        <div>
          <Button variant="outline" onClick={record} loading={recording} disabled={!versionId}>
            Record this version
          </Button>
        </div>
        {message ? (
          <p role="status" className="text-sm">
            {message}
          </p>
        ) : null}
        {error ? <ErrorState description={error} /> : null}
      </div>

      {progress.summary ? (
        <section aria-labelledby="goal-summary" className="flex flex-col gap-4">
          <h3 id="goal-summary" className="text-base font-semibold">
            Change since the first cycle
          </h3>
          <p className="text-sm">
            Estimated score {progress.summary.overall_before} to {progress.summary.overall_after} (
            {progress.summary.overall_change !== null && progress.summary.overall_change >= 0
              ? "+"
              : ""}
            {progress.summary.overall_change}).
          </p>
          {progress.summary.categories.map((item) => (
            <div key={item.category} className="flex flex-col gap-1">
              <Progress
                label={`${item.category} (latest)`}
                value={item.after ?? 0}
                tone="primary"
              />
              <p className="text-muted-foreground text-xs">
                Was {item.before ?? "not scored"}, now {item.after ?? "not scored"}.
              </p>
            </div>
          ))}
          <p className="text-sm">{progress.summary.next_action}</p>
        </section>
      ) : (
        <p className="text-muted-foreground text-sm">
          Record {progress.cycles_needed - progress.cycles_recorded} more cycle(s) to see the
          comparison.
        </p>
      )}

      <p className="text-muted-foreground text-xs">
        Scores are estimates from fixed rules, not employer ATS results or hiring probabilities.
      </p>
    </div>
  );
}

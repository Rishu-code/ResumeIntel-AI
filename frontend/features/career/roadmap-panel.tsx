"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { careerApi } from "@/services/career-api";
import { jobsApi } from "@/services/jobs-api";
import type { CareerRoadmap, MilestoneStatus, RoadmapMilestone } from "@/types/career";
import type { JobMatch } from "@/types/jobs";

const MILESTONE_LABEL: Record<MilestoneStatus, string> = {
  pending: "Pending",
  in_progress: "In progress",
  done: "Done",
};

const MILESTONE_TONE: Record<MilestoneStatus, "neutral" | "primary" | "success"> = {
  pending: "neutral",
  in_progress: "primary",
  done: "success",
};

/** Roadmaps with their milestones. Steps can be added from a saved job match. */
export function RoadmapPanel() {
  const [roadmaps, setRoadmaps] = useState<CareerRoadmap[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    careerApi
      .roadmaps()
      .then((list) => {
        if (active) setRoadmaps(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load your roadmaps."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <ErrorState description={error} />;
  if (!roadmaps) return <Skeleton className="h-64 w-full" />;

  const selected = roadmaps.find((r) => r.id === selectedId) ?? roadmaps[0] ?? null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Roadmaps</CardTitle>
        <CardDescription>
          A roadmap is a list of milestones toward a target role. Milestones can come from the gaps
          in a job match. Resources shown are only the ones that were checked.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <CreateRoadmap
          onCreated={(roadmap) => {
            setRoadmaps((current) => [roadmap, ...(current ?? [])]);
            setSelectedId(roadmap.id);
          }}
        />

        {roadmaps.length === 0 ? (
          <EmptyState
            title="No roadmaps yet"
            description="Create a roadmap above to start tracking the steps toward a role."
          />
        ) : (
          <>
            <Field id="roadmap-select" label="Roadmap">
              {(props) => (
                <Select
                  {...props}
                  value={selected?.id ?? ""}
                  onChange={(e) => setSelectedId(e.target.value)}
                >
                  {roadmaps.map((roadmap) => (
                    <option key={roadmap.id} value={roadmap.id}>
                      {roadmap.title} ({roadmap.status})
                    </option>
                  ))}
                </Select>
              )}
            </Field>
            {selected ? <RoadmapDetail key={selected.id} roadmap={selected} /> : null}
          </>
        )}
      </CardContent>
    </Card>
  );
}

function CreateRoadmap({ onCreated }: { onCreated: (roadmap: CareerRoadmap) => void }) {
  const [title, setTitle] = useState("");
  const [targetRole, setTargetRole] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const roadmap = await careerApi.createRoadmap({
        title: title.trim(),
        target_role: targetRole.trim(),
        status: "active",
      });
      onCreated(roadmap);
      setTitle("");
      setTargetRole("");
    } catch (err: unknown) {
      setError(errorMessage(err, "The roadmap could not be created."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      className="grid gap-4 sm:grid-cols-[1fr_1fr_auto] sm:items-end"
      noValidate
    >
      <Field id="roadmap-title" label="Roadmap title">
        {(props) => (
          <Input
            {...props}
            value={title}
            maxLength={200}
            required
            onChange={(e) => setTitle(e.target.value)}
          />
        )}
      </Field>
      <Field id="roadmap-role" label="Target role">
        {(props) => (
          <Input
            {...props}
            value={targetRole}
            maxLength={200}
            required
            onChange={(e) => setTargetRole(e.target.value)}
          />
        )}
      </Field>
      <Button type="submit" loading={saving} disabled={!title.trim() || !targetRole.trim()}>
        Create roadmap
      </Button>
      {error ? (
        <div className="sm:col-span-3">
          <ErrorState description={error} />
        </div>
      ) : null}
    </form>
  );
}

function RoadmapDetail({ roadmap }: { roadmap: CareerRoadmap }) {
  const [milestones, setMilestones] = useState<RoadmapMilestone[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function reload() {
    try {
      setMilestones(await careerApi.milestones(roadmap.id));
      setError(null);
    } catch (err: unknown) {
      setError(errorMessage(err, "Milestones could not be loaded."));
    }
  }

  useEffect(() => {
    let active = true;
    careerApi
      .milestones(roadmap.id)
      .then((list) => {
        if (active) setMilestones(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Milestones could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, [roadmap.id]);

  if (error) return <ErrorState description={error} />;
  if (!milestones) return <Skeleton className="h-40 w-full" />;

  return (
    <div className="flex flex-col gap-6">
      <GenerateFromMatch roadmapId={roadmap.id} onGenerated={reload} />
      <AddMilestone roadmapId={roadmap.id} nextPosition={milestones.length + 1} onAdded={reload} />

      {milestones.length === 0 ? (
        <p className="text-muted-foreground text-sm">No milestones yet.</p>
      ) : (
        <ol className="flex flex-col gap-3">
          {milestones.map((milestone) => (
            <MilestoneRow key={milestone.id} milestone={milestone} onChanged={reload} />
          ))}
        </ol>
      )}
    </div>
  );
}

function MilestoneRow({
  milestone,
  onChanged,
}: {
  milestone: RoadmapMilestone;
  onChanged: () => Promise<void>;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function changeStatus(status: MilestoneStatus) {
    setBusy(true);
    setError(null);
    try {
      await careerApi.setMilestoneStatus(milestone.id, status);
      await onChanged();
    } catch (err: unknown) {
      setError(errorMessage(err, "The status could not be changed."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="border-border flex flex-col gap-2 rounded-lg border p-4">
      <div className="flex flex-wrap items-center gap-3">
        <span className="text-muted-foreground text-xs">Step {milestone.position}</span>
        <p className="font-medium">{milestone.title}</p>
        <Badge tone={MILESTONE_TONE[milestone.status]}>{MILESTONE_LABEL[milestone.status]}</Badge>
      </div>
      {milestone.description ? (
        <p className="text-muted-foreground text-sm">{milestone.description}</p>
      ) : null}
      <div className="flex flex-wrap items-center gap-2">
        <label className="text-sm" htmlFor={`status-${milestone.id}`}>
          Status
        </label>
        <Select
          id={`status-${milestone.id}`}
          className="h-9 w-auto"
          value={milestone.status}
          disabled={busy}
          onChange={(e) => changeStatus(e.target.value as MilestoneStatus)}
        >
          {(Object.keys(MILESTONE_LABEL) as MilestoneStatus[]).map((status) => (
            <option key={status} value={status}>
              {MILESTONE_LABEL[status]}
            </option>
          ))}
        </Select>
      </div>
      {error ? <ErrorState description={error} /> : null}
    </li>
  );
}

function AddMilestone({
  roadmapId,
  nextPosition,
  onAdded,
}: {
  roadmapId: string;
  nextPosition: number;
  onAdded: () => Promise<void>;
}) {
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await careerApi.createMilestone({
        roadmap: roadmapId,
        title: title.trim(),
        description: description.trim(),
      });
      setTitle("");
      setDescription("");
      await onAdded();
    } catch (err: unknown) {
      setError(errorMessage(err, `Step ${nextPosition} could not be added.`));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-3" noValidate>
      <h3 className="text-sm font-semibold">Add a step</h3>
      <Field id={`milestone-title-${roadmapId}`} label="Step title">
        {(props) => (
          <Input
            {...props}
            value={title}
            maxLength={200}
            onChange={(e) => setTitle(e.target.value)}
          />
        )}
      </Field>
      <Field id={`milestone-desc-${roadmapId}`} label="Details (optional)">
        {(props) => (
          <Textarea
            {...props}
            value={description}
            maxLength={1000}
            onChange={(e) => setDescription(e.target.value)}
          />
        )}
      </Field>
      {error ? <ErrorState description={error} /> : null}
      <div>
        <Button type="submit" variant="outline" loading={saving} disabled={!title.trim()}>
          Add step
        </Button>
      </div>
    </form>
  );
}

function GenerateFromMatch({
  roadmapId,
  onGenerated,
}: {
  roadmapId: string;
  onGenerated: () => Promise<void>;
}) {
  const [matches, setMatches] = useState<JobMatch[] | null>(null);
  const [matchId, setMatchId] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    jobsApi
      .matches()
      .then((list) => {
        if (active) setMatches(list);
      })
      .catch(() => {
        if (active) setMatches([]);
      });
    return () => {
      active = false;
    };
  }, []);

  async function generate() {
    if (!matchId) return;
    setBusy(true);
    setError(null);
    setMessage(null);
    try {
      const result = await careerApi.generateSteps(roadmapId, matchId);
      setMessage(`Added ${result.created} step(s). ${result.skipped} gap(s) already had a step.`);
      await onGenerated();
    } catch (err: unknown) {
      setError(errorMessage(err, "Steps could not be generated from this match."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <h3 className="text-sm font-semibold">Add steps from a job match</h3>
      {matches && matches.length === 0 ? (
        <p className="text-muted-foreground text-sm">
          Run a job match first to add steps from its gaps.
        </p>
      ) : (
        <div className="grid items-end gap-3 sm:grid-cols-[1fr_auto]">
          <Field id={`match-${roadmapId}`} label="Job match">
            {(props) => (
              <Select {...props} value={matchId} onChange={(e) => setMatchId(e.target.value)}>
                <option value="">Choose a match</option>
                {(matches ?? []).map((match) => (
                  <option key={match.id} value={match.id}>
                    Match score {match.score}
                  </option>
                ))}
              </Select>
            )}
          </Field>
          <Button variant="outline" onClick={generate} loading={busy} disabled={!matchId}>
            Add steps
          </Button>
        </div>
      )}
      {message ? (
        <p role="status" className="text-sm">
          {message}
        </p>
      ) : null}
      {error ? <ErrorState description={error} /> : null}
    </div>
  );
}

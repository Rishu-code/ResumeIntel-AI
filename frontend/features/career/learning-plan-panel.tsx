"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import { LearningPlanResult } from "@/features/career/learning-plan-result";
import { errorMessage } from "@/lib/error-message";
import { jobsApi } from "@/services/jobs-api";
import { learningPlanApi } from "@/services/learning-plan-api";
import {
  EXPERIENCE_LEVELS,
  LEARNING_STYLES,
  PLAN_DURATIONS,
  type LearningPlanRequest,
  type LearningPlanResponse,
  type PlanDuration,
} from "@/types/learning-plan";
import type { JobDescription, JobMatch } from "@/types/jobs";

const MAX_SKILLS = 60;
const MAX_SKILL_LENGTH = 60;

const LEVEL_OPTIONS: Record<(typeof EXPERIENCE_LEVELS)[number], string> = {
  student: "Student",
  junior: "Junior",
  mid: "Mid-level",
  senior: "Senior",
};

const STYLE_OPTIONS: Record<(typeof LEARNING_STYLES)[number], string> = {
  reading: "Reading",
  video: "Video",
  hands_on: "Hands-on practice",
  project: "Project-led",
};

/** Splits "python, sql ,docker" into trimmed, de-duplicated names within the API limits. */
export function parseSkills(text: string): string[] {
  const seen = new Set<string>();
  const out: string[] = [];
  for (const raw of text.split(",")) {
    const name = raw.trim().slice(0, MAX_SKILL_LENGTH);
    if (!name || seen.has(name.toLowerCase())) continue;
    seen.add(name.toLowerCase());
    out.push(name);
    if (out.length === MAX_SKILLS) break;
  }
  return out;
}

/** Plan builder: pick a finished job match, set the study plan, and see the result. */
export function LearningPlanPanel() {
  const [matches, setMatches] = useState<JobMatch[] | null>(null);
  const [jobs, setJobs] = useState<Record<string, JobDescription>>({});
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([jobsApi.matches(), jobsApi.list()])
      .then(([matchList, jobList]) => {
        if (!active) return;
        setMatches(matchList.filter((m) => m.status === "completed"));
        setJobs(Object.fromEntries(jobList.map((job) => [job.id, job])));
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "Could not load your job matches."));
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Learning plan</CardTitle>
        <CardDescription>
          Build a plan from one of your job matches. Skills are ordered so prerequisites come first.
          Hours and weeks are estimates.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-8">
        {loadError ? (
          <p role="alert" className="text-error-text text-sm">
            {loadError}
          </p>
        ) : null}
        {!loadError && matches === null ? <Skeleton className="h-48 w-full" /> : null}
        {matches && matches.length === 0 ? (
          <EmptyState
            title="No finished job match yet"
            description="Match a job description against a resume first. The plan is built from that match."
          />
        ) : null}
        {matches && matches.length > 0 ? <PlanForm matches={matches} jobs={jobs} /> : null}
      </CardContent>
    </Card>
  );
}

function PlanForm({
  matches,
  jobs,
}: {
  matches: JobMatch[];
  jobs: Record<string, JobDescription>;
}) {
  const [matchId, setMatchId] = useState(matches[0]?.id ?? "");
  const [duration, setDuration] = useState<PlanDuration>(30);
  const [hours, setHours] = useState("5");
  const [level, setLevel] = useState<(typeof EXPERIENCE_LEVELS)[number]>("junior");
  const [style, setStyle] = useState<(typeof LEARNING_STYLES)[number]>("hands_on");
  const [skills, setSkills] = useState("");
  const [role, setRole] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<LearningPlanResponse | null>(null);

  const hoursNumber = Number(hours);
  const hoursValid = Number.isInteger(hoursNumber) && hoursNumber >= 1 && hoursNumber <= 40;

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!hoursValid) {
      setError("Study hours must be a whole number from 1 to 40.");
      return;
    }
    const body: LearningPlanRequest = {
      job_match: matchId,
      duration_days: duration,
      study_hours_per_week: hoursNumber,
      experience_level: level,
      learning_style: style,
      existing_skills: parseSkills(skills),
      target_role: role.trim(),
    };
    setBusy(true);
    setError(null);
    try {
      setResult(await learningPlanApi.build(body));
    } catch (err) {
      setResult(null);
      setError(errorMessage(err, "Could not build the plan. Try again."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex flex-col gap-8">
      <form onSubmit={onSubmit} noValidate className="grid gap-4 sm:grid-cols-2">
        <Field id="plan-match" label="Job match">
          {(props) => (
            <Select {...props} value={matchId} onChange={(e) => setMatchId(e.target.value)}>
              {matches.map((match) => (
                <option key={match.id} value={match.id}>
                  {jobs[match.job]?.title ?? "Job"}
                  {match.score !== null ? ` (match estimate ${match.score})` : ""}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="plan-duration" label="Learning duration">
          {(props) => (
            <Select
              {...props}
              value={String(duration)}
              onChange={(e) => setDuration(Number(e.target.value) as PlanDuration)}
            >
              {PLAN_DURATIONS.map((days) => (
                <option key={days} value={days}>
                  {days} days
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="plan-hours" label="Study hours per week" hint="Whole number from 1 to 40.">
          {(props) => (
            <Input
              {...props}
              type="number"
              min={1}
              max={40}
              step={1}
              value={hours}
              onChange={(e) => setHours(e.target.value)}
            />
          )}
        </Field>
        <Field id="plan-level" label="Experience level">
          {(props) => (
            <Select
              {...props}
              value={level}
              onChange={(e) => setLevel(e.target.value as (typeof EXPERIENCE_LEVELS)[number])}
            >
              {EXPERIENCE_LEVELS.map((value) => (
                <option key={value} value={value}>
                  {LEVEL_OPTIONS[value]}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="plan-style" label="Preferred learning style">
          {(props) => (
            <Select
              {...props}
              value={style}
              onChange={(e) => setStyle(e.target.value as (typeof LEARNING_STYLES)[number])}
            >
              {LEARNING_STYLES.map((value) => (
                <option key={value} value={value}>
                  {STYLE_OPTIONS[value]}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="plan-role" label="Target role (optional)">
          {(props) => (
            <Input
              {...props}
              maxLength={120}
              value={role}
              onChange={(e) => setRole(e.target.value)}
            />
          )}
        </Field>
        <div className="sm:col-span-2">
          <Field
            id="plan-skills"
            label="Skills you already have (optional)"
            hint="Separate skills with commas, for example: python, sql, git."
          >
            {(props) => (
              <Textarea
                {...props}
                rows={2}
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
              />
            )}
          </Field>
        </div>
        <div className="flex flex-col gap-2 sm:col-span-2">
          {error ? (
            <p role="alert" className="text-error-text text-sm">
              {error}
            </p>
          ) : null}
          <div>
            <Button type="submit" loading={busy} disabled={!matchId}>
              Build plan
            </Button>
          </div>
        </div>
      </form>
      {result ? <LearningPlanResult data={result} /> : null}
    </div>
  );
}

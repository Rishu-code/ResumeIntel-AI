"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Select } from "@/components/ui/form";
import { JobPicker, VersionPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { recruiterApi } from "@/services/interview-practice-api";
import {
  RECRUITER_MODE_LABEL,
  type RecruiterMode,
  type RecruiterResult,
  type RecruiterSimulation,
} from "@/types/interview-practice";

const MODE_DESCRIPTION: Record<RecruiterMode, string> = {
  hr: "Looks first at clarity and an easy-to-scan layout.",
  technical: "Looks for named tools, the work done with them, and depth.",
  hiring_manager: "Asks what changed because of the work and whether it fits the team.",
  startup: "Looks for ownership, breadth and things shipped end to end.",
  enterprise: "Looks for structured sections, process and documented scope.",
};

function LinesNote({ lines }: { lines: number[] }) {
  if (lines.length === 0) return null;
  return <span className="text-muted-foreground text-xs"> (resume lines {lines.join(", ")})</span>;
}

/** One simulated recruiter's feedback. Everything here is an AI simulation for practice. */
export function RecruiterResultView({ result }: { result: RecruiterResult }) {
  return (
    <div className="flex flex-col gap-6">
      <div role="note" className="bg-warning/10 rounded-lg p-4 text-sm">
        <p className="font-semibold">AI simulation, not a hiring decision</p>
        <p>{result.disclaimer}</p>
      </div>

      <section aria-labelledby="first-impression" className="flex flex-col gap-2">
        <h3 id="first-impression" className="text-base font-semibold">
          First impression ({result.mode_label})
        </h3>
        <ul className="list-disc pl-5 text-sm">
          {result.first_impression.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="clarity" className="flex flex-col gap-2">
        <h3 id="clarity" className="flex items-center gap-2 text-base font-semibold">
          Resume clarity <Badge tone="neutral">{result.resume_clarity.level}</Badge>
        </h3>
        <ul className="list-disc pl-5 text-sm">
          {result.resume_clarity.points.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="qualifications" className="flex flex-col gap-2">
        <h3 id="qualifications" className="text-base font-semibold">
          Relevant qualifications
        </h3>
        <p className="text-muted-foreground text-sm">{result.relevant_qualifications.note}</p>
        {result.relevant_qualifications.job_used ? (
          <div className="grid gap-3 text-sm sm:grid-cols-2">
            <div>
              <p className="font-medium">Matched required skills</p>
              <p>{result.relevant_qualifications.matched.join(", ") || "None found"}</p>
            </div>
            <div>
              <p className="font-medium">Required skills not found</p>
              <p>{result.relevant_qualifications.missing_required.join(", ") || "None"}</p>
            </div>
          </div>
        ) : null}
      </section>

      <section aria-labelledby="strengths" className="flex flex-col gap-2">
        <h3 id="strengths" className="text-base font-semibold">
          Strengths
        </h3>
        {result.strengths.length === 0 ? (
          <p className="text-muted-foreground text-sm">No strong signal was found in the text.</p>
        ) : (
          <ul className="list-disc pl-5 text-sm">
            {result.strengths.map((item) => (
              <li key={item.text}>
                {item.text}
                <LinesNote lines={item.lines} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="concerns" className="flex flex-col gap-2">
        <h3 id="concerns" className="text-base font-semibold">
          Potential concerns
        </h3>
        {result.potential_concerns.length === 0 ? (
          <p className="text-muted-foreground text-sm">No concern was found by these rules.</p>
        ) : (
          <ul className="list-disc pl-5 text-sm">
            {result.potential_concerns.map((item) => (
              <li key={item.text}>
                {item.text}
                <LinesNote lines={item.lines} />
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="sim-questions" className="flex flex-col gap-2">
        <h3 id="sim-questions" className="text-base font-semibold">
          Questions this recruiter might ask
        </h3>
        <ol className="list-decimal pl-5 text-sm">
          {result.interview_questions.map((q) => (
            <li key={q}>{q}</li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="improvements" className="flex flex-col gap-2">
        <h3 id="improvements" className="text-base font-semibold">
          Recommended improvements
        </h3>
        <ul className="list-disc pl-5 text-sm">
          {result.recommended_improvements.map((item) => (
            <li key={item}>{item}</li>
          ))}
        </ul>
      </section>

      <p className="text-muted-foreground text-xs">{result.scope_note}</p>
    </div>
  );
}

/** Runs a simulation for one resume version, optionally against a job, and keeps past runs. */
export function RecruiterSimulationPanel() {
  const [mode, setMode] = useState<RecruiterMode>("hr");
  const [resumeId, setResumeId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [jobId, setJobId] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [current, setCurrent] = useState<RecruiterSimulation | null>(null);
  const [past, setPast] = useState<RecruiterSimulation[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    recruiterApi
      .list()
      .then((list) => {
        if (active) setPast(list);
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "Past simulations could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, []);

  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!versionId || running) return;
    setRunning(true);
    setError(null);
    try {
      const simulation = await recruiterApi.run({
        mode,
        resume_version: versionId,
        job: jobId || null,
      });
      setCurrent(simulation);
      setPast((list) => [simulation, ...(list ?? [])]);
    } catch (err) {
      setError(
        errorMessage(err, "The simulation could not run. Check your choices and try again."),
      );
    } finally {
      setRunning(false);
    }
  }

  async function remove(id: string) {
    setError(null);
    try {
      await recruiterApi.remove(id);
      setPast((list) => (list ?? []).filter((item) => item.id !== id));
      setCurrent((item) => (item?.id === id ? null : item));
    } catch (err) {
      setError(errorMessage(err, "The simulation could not be deleted. Try again."));
    }
  }

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>Run a recruiter simulation</CardTitle>
          <CardDescription>
            Choose a viewpoint. The feedback is an AI simulation built from fixed rules on your
            text. It is not a hiring decision.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form onSubmit={run} noValidate className="flex flex-col gap-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field id="recruiter-mode" label="Recruiter" hint={MODE_DESCRIPTION[mode]}>
                {(props) => (
                  <Select
                    {...props}
                    value={mode}
                    onChange={(e) => setMode(e.target.value as RecruiterMode)}
                  >
                    {(Object.keys(RECRUITER_MODE_LABEL) as RecruiterMode[]).map((m) => (
                      <option key={m} value={m}>
                        {RECRUITER_MODE_LABEL[m]}
                      </option>
                    ))}
                  </Select>
                )}
              </Field>
              <JobPicker
                id="recruiter-job"
                label="Job (optional)"
                value={jobId}
                onChange={setJobId}
              />
            </div>
            <VersionPicker
              id="recruiter-version"
              label="Resume version"
              value={versionId}
              onChange={setVersionId}
              resumeId={resumeId}
              onResumeChange={setResumeId}
            />
            {error ? (
              <p role="alert" className="text-error-text text-sm">
                {error}
              </p>
            ) : null}
            <div>
              <Button type="submit" disabled={!versionId} loading={running}>
                Run simulation
              </Button>
            </div>
          </form>
        </CardContent>
      </Card>

      {current ? (
        <Card>
          <CardHeader>
            <CardTitle>{current.result.mode_label}</CardTitle>
          </CardHeader>
          <CardContent>
            <RecruiterResultView result={current.result} />
          </CardContent>
        </Card>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Past simulations</CardTitle>
        </CardHeader>
        <CardContent>
          {loadError ? (
            <ErrorState description={loadError} />
          ) : !past ? (
            <Skeleton className="h-24 w-full" />
          ) : past.length === 0 ? (
            <EmptyState
              title="No simulations yet"
              description="Run one above. Past runs are kept until you delete them."
            />
          ) : (
            <ul className="flex flex-col gap-3">
              {past.map((item) => (
                <li
                  key={item.id}
                  className="border-border flex flex-wrap items-center justify-between gap-3 rounded-lg border p-3 text-sm"
                >
                  <span>
                    {RECRUITER_MODE_LABEL[item.mode]} ·{" "}
                    {new Date(item.created_at).toLocaleDateString()}
                  </span>
                  <span className="flex gap-2">
                    <Button variant="outline" size="sm" onClick={() => setCurrent(item)}>
                      View
                      <span className="sr-only">
                        {" "}
                        simulation from {new Date(item.created_at).toLocaleDateString()}
                      </span>
                    </Button>
                    <Button variant="ghost" size="sm" onClick={() => void remove(item.id)}>
                      Delete<span className="sr-only"> simulation</span>
                    </Button>
                  </span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

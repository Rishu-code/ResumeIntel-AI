"use client";

import { useEffect, useMemo, useState } from "react";

import { Button, buttonClass } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Select, Textarea } from "@/components/ui/form";
import { JobPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { cn } from "@/lib/utils";
import { optimizerApi, versionExportUrl } from "@/services/optimizer-api";
import { resumesApi } from "@/services/resumes-api";
import type {
  CriticStatus,
  OptimizationCompare,
  OptimizationRun,
  OptimizationSuggestion,
} from "@/types/optimizer";
import type { VersionSummary } from "@/types/resumes";

const CRITIC_LABEL: Record<CriticStatus, string> = {
  accepted: "Checks passed",
  needs_confirmation: "Needs your confirmation",
  rejected: "Blocked by checks",
};

const CRITIC_TONE: Record<CriticStatus, "success" | "warning" | "error"> = {
  accepted: "success",
  needs_confirmation: "warning",
  rejected: "error",
};

/**
 * Optimizer for one resume. Suggestions come from the pipeline on the latest version. Nothing is
 * changed until you accept or edit a suggestion and apply the run, which saves a new version.
 */
export function OptimizerPanel({ resumeId }: { resumeId: string }) {
  const [versions, setVersions] = useState<VersionSummary[] | null>(null);
  const [runs, setRuns] = useState<OptimizationRun[] | null>(null);
  const [selectedId, setSelectedId] = useState<string>("");
  const [jobId, setJobId] = useState("");
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const latest = useMemo(() => {
    if (!versions || versions.length === 0) return null;
    return versions.reduce((a, b) => (b.version_number > a.version_number ? b : a));
  }, [versions]);

  const resumeRuns = useMemo(() => {
    if (!runs || !versions) return [];
    const ids = new Set(versions.map((v) => v.id));
    return runs.filter((run) => ids.has(run.resume_version_id));
  }, [runs, versions]);

  const selected = resumeRuns.find((run) => run.id === selectedId) ?? resumeRuns[0] ?? null;

  useEffect(() => {
    let active = true;
    Promise.all([resumesApi.versions(resumeId), optimizerApi.runs()])
      .then(([versionList, runList]) => {
        if (!active) return;
        setVersions(versionList);
        setRuns(runList);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load the optimizer."));
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  async function createRun() {
    if (!latest) return;
    setBusy("create");
    setError(null);
    try {
      const run = await optimizerApi.createRun(latest.id, jobId || undefined);
      setRuns((current) => [run, ...(current ?? [])]);
      setSelectedId(run.id);
    } catch (err: unknown) {
      setError(errorMessage(err, "The optimizer run could not be created."));
    } finally {
      setBusy(null);
    }
  }

  function replaceRun(updated: OptimizationRun) {
    setRuns((current) => (current ?? []).map((run) => (run.id === updated.id ? updated : run)));
  }

  if (error && !runs) return <ErrorState description={error} />;
  if (!versions || !runs) return <Skeleton className="h-64 w-full" />;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Resume optimizer</CardTitle>
        <CardDescription>
          Suggested rewrites from the pipeline. Accept, edit or reject each one, then apply the run
          to save a new version. The original version is kept.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        {!latest ? (
          <EmptyState
            title="No version to optimise"
            description="Upload and parse a resume first. The optimizer works on the latest text version."
          />
        ) : (
          <div className="grid items-end gap-4 sm:grid-cols-[1fr_auto]">
            <JobPicker
              id="optimizer-job"
              label={`Target job for version ${latest.version_number} (optional)`}
              value={jobId}
              onChange={setJobId}
            />
            <Button onClick={createRun} loading={busy === "create"}>
              New optimization run
            </Button>
          </div>
        )}

        {error ? <ErrorState description={error} /> : null}

        {resumeRuns.length === 0 ? (
          <p className="text-muted-foreground text-sm">No optimization runs for this resume yet.</p>
        ) : (
          <div className="flex flex-col gap-2">
            <Field id="optimizer-run" label="Run">
              {(props) => (
                <Select
                  {...props}
                  value={selected?.id ?? ""}
                  onChange={(event) => setSelectedId(event.target.value)}
                >
                  {resumeRuns.map((run) => (
                    <option key={run.id} value={run.id}>
                      {new Date(run.created_at).toLocaleString()} ({run.status})
                    </option>
                  ))}
                </Select>
              )}
            </Field>
          </div>
        )}

        {selected ? (
          <RunDetail key={selected.id} run={selected} onChange={replaceRun} onError={setError} />
        ) : null}
      </CardContent>
    </Card>
  );
}

function RunDetail({
  run,
  onChange,
  onError,
}: {
  run: OptimizationRun;
  onChange: (run: OptimizationRun) => void;
  onError: (message: string | null) => void;
}) {
  const [compare, setCompare] = useState<OptimizationCompare | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [applied, setApplied] = useState<number | null>(null);

  const suggestions = run.suggestions ?? [];
  const accepted = suggestions.filter(
    (s) => s.decision === "accepted" || s.decision === "edited",
  ).length;

  function updateSuggestion(updated: OptimizationSuggestion) {
    onChange({
      ...run,
      suggestions: suggestions.map((s) => (s.id === updated.id ? updated : s)),
    });
  }

  async function loadCompare() {
    setBusy("compare");
    onError(null);
    try {
      setCompare(await optimizerApi.compare(run.id));
    } catch (err: unknown) {
      onError(errorMessage(err, "The comparison could not be loaded."));
    } finally {
      setBusy(null);
    }
  }

  async function apply() {
    setBusy("apply");
    onError(null);
    try {
      const result = await optimizerApi.apply(run.id);
      setApplied(result.version_number);
      onChange(await optimizerApi.run(run.id));
    } catch (err: unknown) {
      onError(errorMessage(err, "The changes could not be applied."));
    } finally {
      setBusy(null);
    }
  }

  if (run.status === "failed") {
    return (
      <ErrorState
        title="This run failed"
        description="The optimizer could not finish. Create a new run to try again."
      />
    );
  }

  return (
    <div className="flex flex-col gap-6">
      {suggestions.length === 0 ? (
        <p className="text-muted-foreground text-sm">
          This run kept no suggestions. Rewrites that failed the safety checks are not shown, so the
          resume stays as it is.
        </p>
      ) : (
        <ul className="flex flex-col gap-4">
          {suggestions.map((suggestion) => (
            <SuggestionCard
              key={suggestion.id}
              suggestion={suggestion}
              onUpdated={updateSuggestion}
              onError={onError}
            />
          ))}
        </ul>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <Button variant="outline" onClick={loadCompare} loading={busy === "compare"}>
          Compare with original
        </Button>
        <Button
          onClick={apply}
          loading={busy === "apply"}
          disabled={accepted === 0 || run.result_version_id !== null}
        >
          Apply {accepted} change(s)
        </Button>
        {applied !== null || run.result_version_id ? (
          <span className="text-sm">Saved as version {applied ?? "new"}.</span>
        ) : null}
      </div>

      {run.result_version_id ? (
        <div className="flex flex-wrap gap-3">
          <a
            className={buttonClass("outline", "sm")}
            href={versionExportUrl(run.result_version_id, "docx")}
          >
            Download DOCX
          </a>
          <a
            className={buttonClass("outline", "sm")}
            href={versionExportUrl(run.result_version_id, "txt")}
          >
            Download TXT
          </a>
        </div>
      ) : null}

      {compare ? <CompareSummary compare={compare} /> : null}
    </div>
  );
}

function SuggestionCard({
  suggestion,
  onUpdated,
  onError,
}: {
  suggestion: OptimizationSuggestion;
  onUpdated: (updated: OptimizationSuggestion) => void;
  onError: (message: string | null) => void;
}) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(suggestion.final_text || suggestion.proposed);
  const [confirmed, setConfirmed] = useState(false);
  const [busy, setBusy] = useState(false);

  const needsConfirm = suggestion.critic_status === "needs_confirmation";
  const blocked = suggestion.critic_status === "rejected";

  async function decide(decision: "accepted" | "rejected" | "edited") {
    setBusy(true);
    onError(null);
    try {
      const updated = await optimizerApi.decide(suggestion.id, {
        decision,
        final_text: decision === "edited" ? draft : undefined,
        confirm_new_facts: needsConfirm && confirmed,
      });
      onUpdated(updated);
      setEditing(false);
    } catch (err: unknown) {
      onError(errorMessage(err, "The decision could not be saved."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="border-border flex flex-col gap-4 rounded-lg border p-4">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={CRITIC_TONE[suggestion.critic_status]}>
          {CRITIC_LABEL[suggestion.critic_status]}
        </Badge>
        <Badge tone="neutral">Decision: {suggestion.decision}</Badge>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <div className="flex flex-col gap-1">
          <p className="text-muted-foreground text-xs font-medium uppercase">Original</p>
          <p className="text-sm">{suggestion.original}</p>
        </div>
        <div className="flex flex-col gap-1">
          <p className="text-muted-foreground text-xs font-medium uppercase">Suggested</p>
          <p className="text-sm">{suggestion.final_text || suggestion.proposed}</p>
        </div>
      </div>

      {suggestion.critic_reasons.length > 0 ? (
        <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
          {suggestion.critic_reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      ) : null}

      {editing ? (
        <Field id={`edit-${suggestion.id}`} label="Your wording">
          {(props) => (
            <Textarea
              {...props}
              value={draft}
              maxLength={2000}
              onChange={(event) => setDraft(event.target.value)}
            />
          )}
        </Field>
      ) : null}

      {needsConfirm && !blocked ? (
        <label className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={(event) => setConfirmed(event.target.checked)}
          />
          I confirm the new facts in this suggestion are true for me.
        </label>
      ) : null}

      <div className="flex flex-wrap gap-2">
        {editing ? (
          <>
            <Button
              size="sm"
              onClick={() => decide("edited")}
              loading={busy}
              disabled={!draft.trim() || (needsConfirm && !confirmed)}
            >
              Save my edit
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setEditing(false)}>
              Cancel
            </Button>
          </>
        ) : (
          <>
            <Button
              size="sm"
              onClick={() => decide("accepted")}
              loading={busy}
              disabled={
                blocked || (needsConfirm && !confirmed) || suggestion.decision === "accepted"
              }
            >
              Accept
            </Button>
            <Button
              size="sm"
              variant="outline"
              onClick={() => setEditing(true)}
              disabled={blocked || suggestion.decision === "rejected"}
            >
              Edit
            </Button>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => decide("rejected")}
              loading={busy}
              disabled={suggestion.decision === "rejected"}
            >
              Reject
            </Button>
          </>
        )}
      </div>
    </li>
  );
}

function CompareSummary({ compare }: { compare: OptimizationCompare }) {
  const { original, optimised } = compare.scores;
  return (
    <section
      aria-labelledby="optimizer-compare"
      className={cn("flex flex-col gap-3 rounded-lg border p-4")}
    >
      <h3 id="optimizer-compare" className="text-base font-semibold">
        Comparison {compare.preview ? "(preview, not saved)" : ""}
      </h3>
      <p className="text-sm">
        Estimated score {original.overall} to {optimised.overall}. Coverage {original.confidence}%
        to {optimised.confidence}%.
      </p>
      <p className="text-muted-foreground text-sm">
        Lines added {compare.counts.added ?? 0}, removed {compare.counts.removed ?? 0}.
      </p>
      <p className="text-muted-foreground text-xs">{compare.disclaimer}</p>
    </section>
  );
}

"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { CompareTable } from "@/features/jobs/compare-table";
import { MatchView } from "@/features/jobs/match-view";
import { jobsApi } from "@/services/jobs-api";
import { resumesApi } from "@/services/resumes-api";
import { ApiError } from "@/types/api";
import type { CompareRow, JobDescription, JobMatch } from "@/types/jobs";
import type { ResumeSummary, VersionSummary } from "@/types/resumes";

const EMPTY_FORM = { title: "", company: "", raw_text: "" };
const inputClass =
  "border-border bg-background focus-visible:ring-ring w-full rounded-lg border px-3 py-2 text-sm focus-visible:outline-none focus-visible:ring-2";

function errorMessage(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return "Something went wrong. Please try again.";
}

/** Saved job descriptions, resume version picker, matching and comparison in one place. */
export function JobsWorkspace() {
  const [jobs, setJobs] = useState<JobDescription[] | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [reloadTick, setReloadTick] = useState(0);
  const [resumes, setResumes] = useState<ResumeSummary[] | null>(null);
  const [resumeId, setResumeId] = useState("");
  const [versions, setVersions] = useState<VersionSummary[] | null>(null);
  const [versionId, setVersionId] = useState("");
  const [selected, setSelected] = useState<string[]>([]);
  const [form, setForm] = useState(EMPTY_FORM);
  const [formError, setFormError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [match, setMatch] = useState<JobMatch | null>(null);
  const [compareRows, setCompareRows] = useState<CompareRow[] | null>(null);

  useEffect(() => {
    let active = true;
    jobsApi
      .list()
      .then((list) => {
        if (active) setJobs(list);
      })
      .catch((error: unknown) => {
        if (active) setLoadError(errorMessage(error));
      });
    return () => {
      active = false;
    };
  }, [reloadTick]);

  useEffect(() => {
    let active = true;
    resumesApi
      .list()
      .then((list) => {
        if (!active) return;
        setResumes(list);
        setResumeId((current) => current || list[0]?.id || "");
      })
      .catch(() => {
        if (active) setResumes([]);
      });
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    if (!resumeId) return;
    let active = true;
    resumesApi
      .versions(resumeId)
      .then((list) => {
        if (!active) return;
        const newest = [...list].sort((a, b) => b.version_number - a.version_number)[0];
        setVersions(list);
        setVersionId(newest?.id ?? "");
      })
      .catch(() => {
        if (active) setVersions([]);
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  async function handleCreate(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!form.title.trim()) {
      setFormError("Give the job a title.");
      return;
    }
    if (form.raw_text.trim().length < 20) {
      setFormError("Paste the full job description text (at least 20 characters).");
      return;
    }
    setFormError(null);
    setBusy(true);
    try {
      const created = await jobsApi.create({
        title: form.title.trim(),
        company: form.company.trim(),
        raw_text: form.raw_text,
      });
      setJobs((current) => [created, ...(current ?? [])]);
      setForm(EMPTY_FORM);
      setNotice("Job saved. Choose it and run a match.");
    } catch (error) {
      setFormError(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function runMatch(jobId: string) {
    if (!versionId) {
      setNotice("Choose a resume version first.");
      return;
    }
    setBusy(true);
    setNotice(null);
    setCompareRows(null);
    try {
      setMatch(await jobsApi.match(jobId, versionId));
    } catch (error) {
      setNotice(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function runCompare() {
    if (!versionId || selected.length < 2) return;
    setBusy(true);
    setNotice(null);
    setMatch(null);
    try {
      const response = await jobsApi.compare(selected, versionId);
      setCompareRows(response.rows);
    } catch (error) {
      setNotice(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  async function removeJob(jobId: string) {
    setBusy(true);
    try {
      await jobsApi.remove(jobId);
      setJobs((current) => (current ?? []).filter((job) => job.id !== jobId));
      setSelected((current) => current.filter((id) => id !== jobId));
    } catch (error) {
      setNotice(errorMessage(error));
    } finally {
      setBusy(false);
    }
  }

  function toggle(jobId: string) {
    setSelected((current) =>
      current.includes(jobId) ? current.filter((id) => id !== jobId) : [...current, jobId],
    );
  }

  if (resumes !== null && resumes.length === 0) {
    return (
      <EmptyState
        title="Upload a resume first"
        description="Matching compares a job description with a resume version, so you need at least one resume."
        action={{ label: "Go to resumes", href: "/dashboard/resumes" }}
      />
    );
  }

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_minmax(0,1.6fr)]">
      <div className="flex min-w-0 flex-col gap-6">
        <Card>
          <CardHeader>
            <CardTitle>Add a job description</CardTitle>
            <CardDescription>Paste the text. Files are not read in this version.</CardDescription>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleCreate} className="flex flex-col gap-3" noValidate>
              <label className="flex flex-col gap-1 text-sm font-medium">
                Job title
                <input
                  className={inputClass}
                  value={form.title}
                  onChange={(e) => setForm({ ...form, title: e.target.value })}
                  maxLength={200}
                />
              </label>
              <label className="flex flex-col gap-1 text-sm font-medium">
                Company (optional)
                <input
                  className={inputClass}
                  value={form.company}
                  onChange={(e) => setForm({ ...form, company: e.target.value })}
                  maxLength={200}
                />
              </label>
              <label className="flex flex-col gap-1 text-sm font-medium">
                Job description text
                <textarea
                  className={`${inputClass} min-h-40`}
                  value={form.raw_text}
                  onChange={(e) => setForm({ ...form, raw_text: e.target.value })}
                />
              </label>
              {formError ? (
                <p role="alert" className="text-error-text text-sm">
                  {formError}
                </p>
              ) : null}
              <Button type="submit" disabled={busy}>
                Save job
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Saved jobs</CardTitle>
            <CardDescription>Select two or more to compare them.</CardDescription>
          </CardHeader>
          <CardContent>
            {loadError ? (
              <ErrorState description={loadError} onRetry={() => setReloadTick((t) => t + 1)} />
            ) : jobs === null ? (
              <Skeleton className="h-24 w-full" />
            ) : jobs.length === 0 ? (
              <p className="text-muted-foreground text-sm">No saved jobs yet.</p>
            ) : (
              <ul className="flex flex-col gap-3">
                {jobs.map((job) => (
                  <li
                    key={job.id}
                    className="border-border flex flex-col gap-2 rounded-lg border p-3"
                  >
                    <label className="flex items-start gap-3 text-sm">
                      <input
                        type="checkbox"
                        className="mt-1"
                        checked={selected.includes(job.id)}
                        onChange={() => toggle(job.id)}
                        aria-label={`Select ${job.title} for comparison`}
                      />
                      <span>
                        <span className="font-medium">{job.title}</span>
                        {job.company ? (
                          <span className="text-muted-foreground block">{job.company}</span>
                        ) : null}
                      </span>
                    </label>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        disabled={busy || !versionId}
                        onClick={() => runMatch(job.id)}
                      >
                        Match
                      </Button>
                      <Button
                        type="button"
                        variant="ghost"
                        size="sm"
                        disabled={busy}
                        onClick={() => removeJob(job.id)}
                      >
                        Delete
                      </Button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="flex min-w-0 flex-col gap-6">
        <Card>
          <CardContent className="grid gap-4 pt-6 sm:grid-cols-2">
            <label className="flex flex-col gap-1 text-sm font-medium">
              Resume
              <select
                className={inputClass}
                value={resumeId}
                onChange={(e) => setResumeId(e.target.value)}
              >
                {(resumes ?? []).map((resume) => (
                  <option key={resume.id} value={resume.id}>
                    {resume.title}
                  </option>
                ))}
              </select>
            </label>
            <label className="flex flex-col gap-1 text-sm font-medium">
              Version
              <select
                className={inputClass}
                value={versionId}
                onChange={(e) => setVersionId(e.target.value)}
                disabled={!versions || versions.length === 0}
              >
                {(versions ?? []).map((version) => (
                  <option key={version.id} value={version.id}>
                    Version {version.version_number}
                  </option>
                ))}
              </select>
            </label>
            <div className="sm:col-span-2">
              <Button
                type="button"
                onClick={runCompare}
                disabled={busy || selected.length < 2 || !versionId}
              >
                Compare selected ({selected.length})
              </Button>
            </div>
          </CardContent>
        </Card>

        {notice ? (
          <p role="status" className="text-muted-foreground text-sm">
            {notice}
          </p>
        ) : null}

        {match ? (
          <div className="flex flex-col gap-3">
            <div className="flex justify-end">
              <Link
                href={`/dashboard/jobs/matches/${match.id}` as never}
                className="text-primary text-sm font-semibold underline-offset-4 hover:underline"
              >
                Open this match on its own page
              </Link>
            </div>
            <MatchView match={match} />
          </div>
        ) : null}

        {compareRows ? <CompareTable rows={compareRows} /> : null}

        {!match && !compareRows ? (
          <EmptyState
            title="No results yet"
            description="Run a match on a saved job, or select two or more jobs and compare them."
          />
        ) : null}
      </div>
    </div>
  );
}

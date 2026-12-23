"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input } from "@/components/ui/form";
import { JobPicker, VersionPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { githubApi } from "@/services/github-api";
import {
  GITHUB_FAILURE_MESSAGE,
  type GitHubAnalysis,
  type GitHubPriority,
  type GitHubReport,
} from "@/types/github";

const PRIORITY_TONE: Record<GitHubPriority, "error" | "warning" | "neutral"> = {
  high: "error",
  medium: "warning",
  low: "neutral",
};
const CONSENT_TEXT =
  "I agree that ResumeIntel may read this account's public repositories (READMEs, languages, " +
  "top-level file names and CI workflow files) to produce this report. I understand the report " +
  "describes public repository content. It is not a measure of my ability.";
const PARTIAL_MESSAGE: Record<string, string> = {
  rate_limit_low: "GitHub's rate limit was low, so the analysis stopped early.",
  rate_limited: "GitHub's rate limit was reached, so the analysis stopped early.",
  unavailable: "GitHub could not be reached for some repositories.",
};

/** GitHub profile analysis. Available only when the server feature flag is on. */
export function GitHubAnalyzer() {
  const [history, setHistory] = useState<GitHubAnalysis[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    githubApi
      .list()
      .then((rows) => {
        if (active) setHistory(rows);
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "Could not load your earlier analyses."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (loadError) return <ErrorState description={loadError} />;
  if (history === null) return <Skeleton className="h-64 w-full" />;

  const selected = history.find((row) => row.id === selectedId) ?? history[0] ?? null;

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>Analyse a GitHub profile</CardTitle>
          <CardDescription>
            Public repositories only. Private repositories are never requested, and your own GitHub
            token is never used.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <GitHubForm
            onCreated={(analysis) => {
              setHistory((current) => [analysis, ...(current ?? [])]);
              setSelectedId(analysis.id);
            }}
          />
        </CardContent>
      </Card>

      {history.length === 0 ? (
        <EmptyState
          title="No analyses yet"
          description="Enter a GitHub username and give consent above to start."
        />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Your analyses</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-6">
            <Field id="github-select" label="Choose an analysis">
              {(props) => (
                <select
                  {...props}
                  className="border-input bg-background rounded-md border px-3 py-2 text-sm"
                  value={selected?.id ?? ""}
                  onChange={(event) => setSelectedId(event.target.value)}
                >
                  {history.map((row) => (
                    <option key={row.id} value={row.id}>
                      {row.username} ({row.status})
                    </option>
                  ))}
                </select>
              )}
            </Field>
            {selected ? <GitHubResult analysis={selected} /> : null}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function GitHubForm({ onCreated }: { onCreated: (analysis: GitHubAnalysis) => void }) {
  const [username, setUsername] = useState("");
  const [consent, setConsent] = useState(false);
  const [jobId, setJobId] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!consent) return;
    setBusy(true);
    setError(null);
    try {
      const analysis = await githubApi.create({
        username: username.trim(),
        consent: true,
        job: jobId || null,
        resume_version: versionId || null,
      });
      onCreated(analysis);
    } catch (err: unknown) {
      setError(errorMessage(err, "The GitHub analysis could not be run."));
    } finally {
      setBusy(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
      <Field id="github-username" label="GitHub username">
        {(props) => (
          <Input
            {...props}
            value={username}
            maxLength={39}
            autoComplete="off"
            onChange={(event) => setUsername(event.target.value)}
          />
        )}
      </Field>
      <VersionPicker
        id="github-version"
        label="Resume version to compare with (optional)"
        value={versionId}
        onChange={setVersionId}
        resumeId={resumeId}
        onResumeChange={setResumeId}
      />
      <JobPicker
        id="github-job"
        label="Job to compare with (optional)"
        value={jobId}
        onChange={setJobId}
      />
      <label className="flex items-start gap-3 text-sm">
        <input
          type="checkbox"
          className="mt-1"
          checked={consent}
          onChange={(event) => setConsent(event.target.checked)}
        />
        <span>{CONSENT_TEXT}</span>
      </label>
      {error ? <ErrorState description={error} /> : null}
      <div>
        <Button type="submit" loading={busy} disabled={!consent || !username.trim()}>
          Run analysis
        </Button>
      </div>
      {busy ? (
        <p role="status" className="text-muted-foreground text-sm">
          Reading public repositories. This can take a little while.
        </p>
      ) : null}
    </form>
  );
}

export function GitHubResult({ analysis }: { analysis: GitHubAnalysis }) {
  if (analysis.status === "failed") {
    return (
      <p role="alert" className="text-sm">
        {GITHUB_FAILURE_MESSAGE[analysis.failure_reason] ?? "The analysis could not be completed."}
      </p>
    );
  }
  const report: Partial<GitHubReport> = analysis.report;
  const api = report.api;
  return (
    <div className="flex flex-col gap-8">
      {api?.partial ? (
        <p role="status" className="text-sm">
          {PARTIAL_MESSAGE[api.partial_reason] ??
            "Not every repository was analysed. The most recently updated ones were used."}
        </p>
      ) : null}
      <p className="text-muted-foreground text-sm">{report.disclaimer}</p>
      {report.not_measured ? (
        <p className="text-muted-foreground text-xs">{report.not_measured}</p>
      ) : null}

      <section aria-labelledby="gh-profile" className="flex flex-col gap-3">
        <h3 id="gh-profile" className="text-base font-semibold">
          Profile improvements
        </h3>
        {(report.profile_improvements ?? []).length === 0 ? (
          <p className="text-sm">No profile-level changes suggested.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {(report.profile_improvements ?? []).map((item, index) => (
              <li key={index} className="flex flex-wrap items-start gap-2 text-sm">
                <Badge tone={PRIORITY_TONE[item.priority]}>{item.priority}</Badge>
                <span>{item.action}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section aria-labelledby="gh-repos" className="flex flex-col gap-3">
        <h3 id="gh-repos" className="text-base font-semibold">
          Repositories analysed ({report.repos_analysed ?? 0})
        </h3>
        <ul className="flex flex-col gap-3">
          {(report.repositories ?? []).map((repo) => (
            <li key={repo.name} className="flex flex-col gap-2 rounded-md border p-3 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{repo.name}</span>
                {repo.language ? <Badge tone="neutral">{repo.language}</Badge> : null}
                <Badge tone={repo.readme.present ? "success" : "error"}>
                  {repo.readme.present ? "README" : "No README"}
                </Badge>
                <Badge tone={repo.testing.has_test_folder ? "success" : "warning"}>
                  {repo.testing.has_test_folder ? "Tests folder" : "No tests folder"}
                </Badge>
                <Badge tone={repo.testing.ci_runs_tests ? "success" : "neutral"}>
                  {repo.testing.ci_runs_tests ? "CI runs tests" : "CI tests not seen"}
                </Badge>
                <Badge
                  tone={
                    repo.deployment.deploy_files.length || repo.deployment.deploy_workflow
                      ? "success"
                      : "neutral"
                  }
                >
                  {repo.deployment.deploy_files.length || repo.deployment.deploy_workflow
                    ? "Deployment files"
                    : "No deployment files"}
                </Badge>
              </div>
              <a
                href={repo.url}
                className="text-primary break-all underline"
                target="_blank"
                rel="noopener noreferrer"
              >
                {repo.url}
              </a>
            </li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="gh-recs" className="flex flex-col gap-3">
        <h3 id="gh-recs" className="text-base font-semibold">
          Repository recommendations
        </h3>
        {(report.repository_recommendations ?? []).length === 0 ? (
          <p className="text-sm">No repository changes suggested.</p>
        ) : (
          <ul className="flex flex-col gap-2 text-sm">
            {(report.repository_recommendations ?? []).map((item, index) => (
              <li key={index} className="flex flex-wrap items-start gap-2">
                <Badge tone={PRIORITY_TONE[item.priority]}>{item.priority}</Badge>
                <span className="font-medium">{item.repo}:</span>
                <span>{item.action}</span>
              </li>
            ))}
          </ul>
        )}
      </section>

      {(report.readme_suggestions ?? []).length > 0 ? (
        <section aria-labelledby="gh-readme" className="flex flex-col gap-3">
          <h3 id="gh-readme" className="text-base font-semibold">
            README suggestions
          </h3>
          <p className="text-muted-foreground text-xs">
            Text in [brackets] is for you to fill in with facts you can verify.
          </p>
          {(report.readme_suggestions ?? []).map((block) => (
            <div key={block.repo} className="flex flex-col gap-1 text-sm">
              <span className="font-medium">{block.repo}</span>
              <ul className="list-disc pl-5">
                {block.suggestions.map((text, index) => (
                  <li key={index}>{text}</li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      ) : null}

      <section aria-labelledby="gh-consistency" className="flex flex-col gap-3">
        <h3 id="gh-consistency" className="text-base font-semibold">
          Resume and repositories
        </h3>
        <p className="text-sm">
          Skills on the resume and visible in repositories:{" "}
          {report.consistency?.confirmed.join(", ") || "none"}.
        </p>
        <p className="text-sm">
          On the resume but not visible in these repositories (not disproved):{" "}
          {report.consistency?.resume_not_visible.join(", ") || "none"}.
        </p>
        <p className="text-sm">
          In repositories but not named on the resume:{" "}
          {(report.consistency?.repo_not_in_resume ?? []).map((row) => row.skill).join(", ") ||
            "none"}
          .
        </p>
        {(report.resume_evidence ?? []).length > 0 ? (
          <ul className="flex flex-col gap-1 text-sm">
            {(report.resume_evidence ?? []).map((row, index) => (
              <li key={index}>
                <span className="font-medium">{row.skill}</span>: resume line
                {row.resume_lines.length === 1 ? "" : "s"}{" "}
                {row.resume_lines.join(", ") || "not found"}, shown in {row.repo} ({row.source})
              </li>
            ))}
          </ul>
        ) : null}
      </section>

      {(report.portfolio_ideas ?? []).length > 0 ? (
        <section aria-labelledby="gh-ideas" className="flex flex-col gap-3">
          <h3 id="gh-ideas" className="text-base font-semibold">
            Portfolio project ideas
          </h3>
          <p className="text-muted-foreground text-xs">
            Ideas for skills the analysed repositories do not show. Hours and weeks are estimates.
          </p>
          <ul className="flex flex-col gap-3 text-sm">
            {(report.portfolio_ideas ?? []).map((idea) => (
              <li key={idea.id} className="flex flex-col gap-1 rounded-md border p-3">
                <span className="font-medium">{idea.title}</span>
                <span>{idea.problem_statement}</span>
                <span className="text-muted-foreground">
                  Stack: {idea.technology_stack.join(", ")}. Estimated: {idea.estimated_weeks}{" "}
                  weeks.
                </span>
              </li>
            ))}
          </ul>
        </section>
      ) : null}

      {report.limits ? <p className="text-muted-foreground text-xs">{report.limits}</p> : null}
    </div>
  );
}

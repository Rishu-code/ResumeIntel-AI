"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, Progress } from "@/components/ui/feedback-primitives";
import { ConfidenceBadge } from "@/features/resumes/confidence-badge";
import { STATUS_LABELS, resumeErrorMessage, warningLabel } from "@/features/resumes/labels";
import { useParseJob } from "@/features/resumes/use-parse-job";
import { resumesApi } from "@/services/resumes-api";
import type {
  Extracted,
  ParsedResume,
  ResumePreview as Preview,
  ResumeSummary,
  VersionSummary,
} from "@/types/resumes";

const CONTACT_FIELDS: { key: keyof ParsedResume["contact"]; label: string }[] = [
  { key: "name", label: "Name" },
  { key: "email", label: "Email" },
  { key: "phone", label: "Phone" },
  { key: "location", label: "Location" },
  { key: "github_url", label: "GitHub" },
  { key: "linkedin_url", label: "LinkedIn" },
  { key: "portfolio_url", label: "Portfolio" },
];

function Section({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="grid gap-3" aria-label={title}>
      <h2 className="text-base font-semibold">{title}</h2>
      {children}
    </section>
  );
}

/** One extracted value with its confidence and the page it came from. Missing values say so. */
function ValueRow({ label, field }: { label: string; field: Extracted<string> }) {
  const page = field.evidence[0]?.page;
  return (
    <div className="grid gap-1 border-b py-3 last:border-b-0 sm:grid-cols-[9rem_1fr_auto] sm:items-center sm:gap-4">
      <dt className="text-muted-foreground text-sm">{label}</dt>
      <dd className="min-w-0 text-sm break-words">
        {field.value ?? <span className="text-muted-foreground">Not found in this document</span>}
        {page ? <span className="text-muted-foreground ml-2 text-xs">page {page}</span> : null}
      </dd>
      <ConfidenceBadge confidence={field.confidence} />
    </div>
  );
}

function Chips({ items }: { items: string[] }) {
  return (
    <ul className="flex flex-wrap gap-2">
      {items.map((item) => (
        <li key={item} className="bg-muted rounded-full px-3 py-1 text-xs">
          {item}
        </li>
      ))}
    </ul>
  );
}

function Details({ parsed }: { parsed: ParsedResume }) {
  const { experience, education, projects, certifications, achievements, languages } = parsed;
  return (
    <>
      {experience.value?.length ? (
        <Section title="Work experience">
          <ul className="grid gap-4">
            {experience.value.map((item, index) => (
              <li key={index} className="grid gap-1">
                <p className="font-medium">
                  {item.title ?? "Role not stated"}
                  {item.company ? ` · ${item.company}` : ""}
                </p>
                {item.start || item.end ? (
                  <p className="text-muted-foreground text-xs">
                    {[item.start, item.end].filter(Boolean).join(" to ")}
                  </p>
                ) : null}
                {item.highlights.length ? (
                  <ul className="list-disc pl-5 text-sm">
                    {item.highlights.map((line, i) => (
                      <li key={i}>{line}</li>
                    ))}
                  </ul>
                ) : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {education.value?.length ? (
        <Section title="Education">
          <ul className="grid gap-3 text-sm">
            {education.value.map((item, index) => (
              <li key={index}>
                <p className="font-medium">{item.institution ?? "Institution not stated"}</p>
                <p className="text-muted-foreground">
                  {[item.degree, [item.start, item.end].filter(Boolean).join(" to ")]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {projects.value?.length ? (
        <Section title="Projects">
          <ul className="grid gap-3 text-sm">
            {projects.value.map((item, index) => (
              <li key={index}>
                <p className="font-medium">{item.name ?? "Untitled project"}</p>
                {item.description ? <p>{item.description}</p> : null}
                {item.url ? <p className="text-xs break-all">{item.url}</p> : null}
              </li>
            ))}
          </ul>
        </Section>
      ) : null}

      {certifications.value?.length ? (
        <Section title="Certifications">
          <ul className="list-disc pl-5 text-sm">
            {certifications.value.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </Section>
      ) : null}

      {achievements.value?.length ? (
        <Section title="Achievements">
          <ul className="list-disc pl-5 text-sm">
            {achievements.value.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </Section>
      ) : null}

      {languages.value?.length ? (
        <Section title="Languages">
          <Chips items={languages.value} />
        </Section>
      ) : null}
    </>
  );
}

export function ResumePreview({ resumeId }: { resumeId: string }) {
  const router = useRouter();
  const [resume, setResume] = useState<ResumeSummary | null>(null);
  const [preview, setPreview] = useState<Preview | null>(null);
  const [versions, setVersions] = useState<VersionSummary[]>([]);
  const [activeVersion, setActiveVersion] = useState<string | undefined>(undefined);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [busy, setBusy] = useState(false);

  // Each reload fetches the resume again: on first load, after a parse ends, and after a re-parse.
  const [reloadTick, setReloadTick] = useState(0);
  const reload = useCallback(() => setReloadTick((tick) => tick + 1), []);

  const job = useParseJob(
    resume?.latest_parse_job?.id ?? null,
    resume?.latest_parse_job ?? null,
    reload,
  );
  // The live job wins; the resume's own latest job covers the first render before polling starts.
  const current = job ?? resume?.latest_parse_job ?? null;
  const status = current?.status;

  useEffect(() => {
    let active = true;
    resumesApi
      .get(resumeId)
      .then((next) => {
        if (active) setResume(next);
      })
      .catch((caught: unknown) => {
        if (active) setError(resumeErrorMessage(caught));
      });
    return () => {
      active = false;
    };
  }, [resumeId, reloadTick]);

  useEffect(() => {
    if (status !== "succeeded") return;
    let active = true;
    Promise.all([resumesApi.preview(resumeId, activeVersion), resumesApi.versions(resumeId)])
      .then(([nextPreview, nextVersions]) => {
        if (!active) return;
        setPreview(nextPreview);
        setVersions(nextVersions);
      })
      .catch((caught: unknown) => {
        if (active) setError(resumeErrorMessage(caught));
      });
    return () => {
      active = false;
    };
  }, [resumeId, status, activeVersion]);

  async function reparse() {
    setBusy(true);
    setError(null);
    try {
      await resumesApi.parse(resumeId);
      setActiveVersion(undefined);
      reload();
    } catch (caught) {
      setError(resumeErrorMessage(caught));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    setBusy(true);
    try {
      await resumesApi.remove(resumeId);
      router.push("/dashboard/resumes");
      router.refresh();
    } catch (caught) {
      setError(resumeErrorMessage(caught));
      setBusy(false);
    }
  }

  if (error && !resume) {
    return (
      <p role="alert" className="text-error-text text-sm">
        {error}
      </p>
    );
  }
  if (!resume) {
    return <p className="text-muted-foreground text-sm">Loading resume…</p>;
  }

  const parsing = status === "queued" || status === "running";
  const failed = status === "failed";

  return (
    <div className="grid gap-6">
      <Card>
        <CardHeader>
          <CardTitle>{resume.title}</CardTitle>
          <CardDescription>
            {resume.source_file
              ? `${resume.source_file.original_name} · ${resume.source_file.extension.toUpperCase()}`
              : "No original file stored"}
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4">
          <div className="flex flex-wrap items-center gap-3">
            {status ? (
              <Badge
                tone={
                  status === "succeeded" ? "success" : status === "failed" ? "error" : "primary"
                }
              >
                {STATUS_LABELS[status]}
              </Badge>
            ) : (
              <Badge>No parse yet</Badge>
            )}
            {preview ? (
              <span className="text-sm">
                Overall parsing confidence:{" "}
                <ConfidenceBadge confidence={preview.overall_confidence} />
              </span>
            ) : null}
          </div>

          {parsing && current ? (
            <Progress value={current.progress} label="Parsing this resume" />
          ) : null}

          {failed && current ? (
            <p role="alert" className="text-error-text text-sm">
              {current.error_message || warningLabel(current.error_code)}
            </p>
          ) : null}

          {error ? (
            <p role="alert" className="text-error-text text-sm">
              {error}
            </p>
          ) : null}

          <div className="flex flex-wrap gap-2">
            {resume.source_file?.available || failed || status === "succeeded" ? (
              <Button
                variant="secondary"
                size="sm"
                loading={busy}
                onClick={reparse}
                disabled={parsing}
              >
                Parse again
              </Button>
            ) : null}
            {confirmDelete ? (
              <>
                <Button variant="danger" size="sm" loading={busy} onClick={remove}>
                  Confirm delete
                </Button>
                <Button variant="ghost" size="sm" onClick={() => setConfirmDelete(false)}>
                  Cancel
                </Button>
              </>
            ) : (
              <Button variant="outline" size="sm" onClick={() => setConfirmDelete(true)}>
                Delete resume
              </Button>
            )}
          </div>
          {confirmDelete ? (
            <p className="text-muted-foreground text-xs">
              This removes the original file now. Parsed text versions are kept until the retention
              period ends.
            </p>
          ) : null}
        </CardContent>
      </Card>

      {preview ? (
        <Card>
          <CardHeader>
            <CardTitle>Parsed result</CardTitle>
            <CardDescription>
              Version {preview.version_number}. Values come only from this document. Missing
              information is shown as not found, not filled in.
            </CardDescription>
          </CardHeader>
          <CardContent className="grid gap-8">
            {preview.parsed.warnings.length ? (
              <div>
                <h2 className="text-base font-semibold">Things to check</h2>
                <ul className="mt-2 list-disc pl-5 text-sm">
                  {preview.parsed.warnings.map((code) => (
                    <li key={code}>{warningLabel(code)}</li>
                  ))}
                </ul>
              </div>
            ) : null}

            <Section title="Contact details">
              <dl>
                {CONTACT_FIELDS.map((field) => (
                  <ValueRow
                    key={field.key}
                    label={field.label}
                    field={preview.parsed.contact[field.key]}
                  />
                ))}
              </dl>
            </Section>

            {preview.parsed.professional_summary.value ? (
              <Section title="Professional summary">
                <p className="text-sm whitespace-pre-line">
                  {preview.parsed.professional_summary.value}
                </p>
              </Section>
            ) : null}

            {preview.parsed.career_objective.value ? (
              <Section title="Career objective">
                <p className="text-sm whitespace-pre-line">
                  {preview.parsed.career_objective.value}
                </p>
              </Section>
            ) : null}

            {preview.parsed.technical_skills.value?.length ? (
              <Section title="Technical skills">
                <Chips items={preview.parsed.technical_skills.value} />
              </Section>
            ) : null}

            {preview.parsed.soft_skills.value?.length ? (
              <Section title="Soft skills">
                <Chips items={preview.parsed.soft_skills.value} />
              </Section>
            ) : null}

            <Details parsed={preview.parsed} />

            <details className="text-sm">
              <summary className="cursor-pointer font-semibold">Extracted text by page</summary>
              <div className="mt-3 grid gap-4">
                {preview.pages.map((page, index) => (
                  <div key={index}>
                    <p className="text-muted-foreground text-xs">
                      {page.number ? `Page ${page.number}` : "Document text"}
                    </p>
                    {page.blocks.map((block, i) => (
                      <p key={i} className="border-l-2 pl-3 whitespace-pre-line">
                        {block.text}
                      </p>
                    ))}
                  </div>
                ))}
              </div>
            </details>
          </CardContent>
        </Card>
      ) : null}

      {versions.length ? (
        <Card>
          <CardHeader>
            <CardTitle>Version history</CardTitle>
            <CardDescription>
              Each parse or edit creates a new version. Versions are never changed.
            </CardDescription>
          </CardHeader>
          <CardContent>
            <ul className="divide-border grid divide-y">
              {versions.map((version) => (
                <li
                  key={version.id}
                  className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm"
                >
                  <span>
                    Version {version.version_number} ·{" "}
                    {version.source === "upload_parsed" ? "Parsed from upload" : "Edited text"} ·{" "}
                    {new Date(version.created_at).toLocaleString()}
                  </span>
                  <span className="flex items-center gap-2">
                    {version.parse_confidence !== null ? (
                      <ConfidenceBadge confidence={version.parse_confidence} />
                    ) : null}
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => setActiveVersion(version.id)}
                      aria-pressed={preview?.version === version.id}
                    >
                      View
                    </Button>
                  </span>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      ) : null}

      <p className="text-sm">
        <Link href="/dashboard/resumes" className="text-primary underline underline-offset-4">
          Back to resumes
        </Link>
      </p>
    </div>
  );
}

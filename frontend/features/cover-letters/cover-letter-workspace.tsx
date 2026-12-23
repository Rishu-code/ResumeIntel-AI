"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Input, Select, Textarea } from "@/components/ui/form";
import { JobPicker, VersionPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { coverLettersApi } from "@/services/cover-letters-api";
import type {
  CoverLetter,
  CoverLetterDraft,
  CoverLetterOutput,
  CoverLetterTone,
} from "@/types/cover-letters";

const TONE_LABEL: Record<CoverLetterTone, string> = {
  professional: "Professional",
  formal: "Formal",
  concise: "Concise",
  enthusiastic: "Enthusiastic",
  fresher: "Fresher",
  experienced: "Experienced professional",
};

/** Cover letters. Drafts are built only from the linked job and resume, and only from facts in them. */
export function CoverLetterWorkspace() {
  const [letters, setLetters] = useState<CoverLetter[] | null>(null);
  const [selectedId, setSelectedId] = useState("");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    coverLettersApi
      .list()
      .then((list) => {
        if (active) setLetters(list);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Could not load your cover letters."));
      });
    return () => {
      active = false;
    };
  }, []);

  if (error) return <ErrorState description={error} />;
  if (!letters) return <Skeleton className="h-64 w-full" />;

  const selected = letters.find((l) => l.id === selectedId) ?? letters[0] ?? null;

  return (
    <div className="flex flex-col gap-10">
      <Card>
        <CardHeader>
          <CardTitle>New cover letter</CardTitle>
          <CardDescription>
            Pick a resume version and, if you like, a job. The draft uses only skills and bullets
            that appear in your resume.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <CreateLetter
            onCreated={(letter) => {
              setLetters((current) => [letter, ...(current ?? [])]);
              setSelectedId(letter.id);
            }}
          />
        </CardContent>
      </Card>

      {letters.length === 0 ? (
        <EmptyState title="No cover letters yet" description="Create one above to start a draft." />
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>Your letters</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-6">
            <Field id="letter-select" label="Choose a letter">
              {(props) => (
                <Select
                  {...props}
                  value={selected?.id ?? ""}
                  onChange={(e) => setSelectedId(e.target.value)}
                >
                  {letters.map((letter) => (
                    <option key={letter.id} value={letter.id}>
                      {letter.title} ({letter.status})
                    </option>
                  ))}
                </Select>
              )}
            </Field>
            {selected ? (
              <LetterEditor
                key={selected.id}
                letter={selected}
                onChanged={(updated) =>
                  setLetters((current) =>
                    (current ?? []).map((l) => (l.id === updated.id ? updated : l)),
                  )
                }
                onDeleted={() => {
                  setLetters((current) => (current ?? []).filter((l) => l.id !== selected.id));
                  setSelectedId("");
                }}
              />
            ) : null}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function CreateLetter({ onCreated }: { onCreated: (letter: CoverLetter) => void }) {
  const [title, setTitle] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [jobId, setJobId] = useState("");
  const [tone, setTone] = useState<CoverLetterTone>("professional");
  const [companyInfo, setCompanyInfo] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      const letter = await coverLettersApi.create({
        title: title.trim(),
        resume_version: versionId || null,
        job: jobId || null,
        tone,
        company_info: companyInfo.trim(),
        body: "",
      });
      onCreated(letter);
      setTitle("");
    } catch (err: unknown) {
      setError(errorMessage(err, "The cover letter could not be created."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id="letter-title" label="Title">
          {(props) => (
            <Input
              {...props}
              value={title}
              maxLength={200}
              onChange={(e) => setTitle(e.target.value)}
            />
          )}
        </Field>
        <Field id="letter-tone" label="Tone">
          {(props) => (
            <Select
              {...props}
              value={tone}
              onChange={(e) => setTone(e.target.value as CoverLetterTone)}
            >
              {(Object.keys(TONE_LABEL) as CoverLetterTone[]).map((value) => (
                <option key={value} value={value}>
                  {TONE_LABEL[value]}
                </option>
              ))}
            </Select>
          )}
        </Field>
      </div>
      <Field id="letter-company" label="Company details you provide (optional)">
        {(props) => (
          <Textarea
            {...props}
            value={companyInfo}
            rows={3}
            maxLength={2000}
            onChange={(e) => setCompanyInfo(e.target.value)}
          />
        )}
      </Field>
      <p className="text-muted-foreground -mt-2 text-xs">
        Only sentences you type here can be used about the company. Nothing is looked up online.
      </p>
      <VersionPicker
        id="letter-version"
        label="Resume version"
        value={versionId}
        onChange={setVersionId}
        resumeId={resumeId}
        onResumeChange={setResumeId}
      />
      <JobPicker id="letter-job" label="Job (optional)" value={jobId} onChange={setJobId} />
      {error ? <ErrorState description={error} /> : null}
      <div>
        <Button type="submit" loading={saving} disabled={!title.trim()}>
          Create letter
        </Button>
      </div>
    </form>
  );
}

function LetterEditor({
  letter,
  onChanged,
  onDeleted,
}: {
  letter: CoverLetter;
  onChanged: (letter: CoverLetter) => void;
  onDeleted: () => void;
}) {
  const [title, setTitle] = useState(letter.title);
  const [body, setBody] = useState(letter.body);
  const [tone, setTone] = useState<CoverLetterTone>(letter.tone);
  const [companyInfo, setCompanyInfo] = useState(letter.company_info);
  const [draft, setDraft] = useState<CoverLetterDraft | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);
  const [confirmingDelete, setConfirmingDelete] = useState(false);

  const isFinal = letter.status === "final";

  async function run(label: string, action: () => Promise<void>, success?: string) {
    setBusy(label);
    setError(null);
    setMessage(null);
    try {
      await action();
      if (success) setMessage(success);
    } catch (err: unknown) {
      setError(errorMessage(err, "That action could not be completed."));
    } finally {
      setBusy(null);
    }
  }

  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    return run(
      "save",
      async () => {
        onChanged(
          await coverLettersApi.update(letter.id, {
            title: title.trim(),
            body,
            tone,
            company_info: companyInfo,
          }),
        );
      },
      "Saved.",
    );
  }

  function setStatus(status: "draft" | "final") {
    return run("status", async () => {
      onChanged(await coverLettersApi.update(letter.id, { status }));
    });
  }

  function createDraft() {
    const hadBody = body.trim() !== "";
    return run(
      "draft",
      async () => {
        const result = await coverLettersApi.draft(letter.id, { tone, company_info: companyInfo });
        setDraft(result);
        setBody(result.body);
        setTone(result.tone);
      },
      hadBody
        ? "New wording written. The facts are the same. Check every line before you use it."
        : "Draft written. Check every line before you use it.",
    );
  }

  function exportLetter(output: CoverLetterOutput) {
    return run(`export-${output}`, () => coverLettersApi.download(letter.id, output, title));
  }

  function remove() {
    return run("delete", async () => {
      await coverLettersApi.remove(letter.id);
      onDeleted();
    });
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-2">
        <Badge tone={isFinal ? "success" : "neutral"}>{isFinal ? "Final" : "Draft"}</Badge>
        {letter.job ? <Badge tone="neutral">Linked job</Badge> : null}
      </div>

      {isFinal ? (
        <p className="text-muted-foreground text-sm">
          This letter is final, so it cannot be edited. Return it to draft to change it.
        </p>
      ) : null}

      <form onSubmit={save} className="flex flex-col gap-4" noValidate>
        <div className="grid gap-4 sm:grid-cols-2">
          <Field id={`edit-title-${letter.id}`} label="Title">
            {(props) => (
              <Input
                {...props}
                value={title}
                disabled={isFinal}
                maxLength={200}
                onChange={(e) => setTitle(e.target.value)}
              />
            )}
          </Field>
          <Field id={`edit-tone-${letter.id}`} label="Tone">
            {(props) => (
              <Select
                {...props}
                value={tone}
                disabled={isFinal}
                onChange={(e) => setTone(e.target.value as CoverLetterTone)}
              >
                {(Object.keys(TONE_LABEL) as CoverLetterTone[]).map((value) => (
                  <option key={value} value={value}>
                    {TONE_LABEL[value]}
                  </option>
                ))}
              </Select>
            )}
          </Field>
        </div>
        <Field id={`edit-body-${letter.id}`} label="Letter">
          {(props) => (
            <Textarea
              {...props}
              value={body}
              disabled={isFinal}
              rows={12}
              maxLength={20000}
              onChange={(e) => setBody(e.target.value)}
            />
          )}
        </Field>
        <Field id={`edit-company-${letter.id}`} label="Company details you provide">
          {(props) => (
            <Textarea
              {...props}
              value={companyInfo}
              disabled={isFinal}
              rows={3}
              maxLength={2000}
              onChange={(e) => setCompanyInfo(e.target.value)}
            />
          )}
        </Field>
        <p className="text-muted-foreground -mt-2 text-xs">
          Only sentences you type here can be used about the company. Nothing is looked up online.
        </p>
        {error ? <ErrorState description={error} /> : null}
        {message ? (
          <p role="status" className="text-sm">
            {message}
          </p>
        ) : null}
        <div className="flex flex-wrap gap-3">
          <Button type="submit" loading={busy === "save"} disabled={isFinal}>
            Save changes
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={createDraft}
            loading={busy === "draft"}
            disabled={isFinal}
          >
            {body.trim() ? "Regenerate wording" : "Write draft from resume and job"}
          </Button>
          {isFinal ? (
            <Button
              type="button"
              variant="outline"
              onClick={() => setStatus("draft")}
              loading={busy === "status"}
            >
              Return to draft
            </Button>
          ) : (
            <Button
              type="button"
              variant="ghost"
              onClick={() => setStatus("final")}
              loading={busy === "status"}
            >
              Mark as final
            </Button>
          )}
        </div>
        <div className="flex flex-wrap gap-3">
          <Button
            type="button"
            variant="outline"
            onClick={() => exportLetter("pdf")}
            loading={busy === "export-pdf"}
            disabled={!body.trim()}
          >
            Download PDF
          </Button>
          <Button
            type="button"
            variant="outline"
            onClick={() => exportLetter("docx")}
            loading={busy === "export-docx"}
            disabled={!body.trim()}
          >
            Download DOCX
          </Button>
        </div>
        <p className="text-muted-foreground text-xs">
          Writing a draft replaces the current letter text. Your resume is not changed.
        </p>
      </form>

      {draft ? (
        <section
          aria-labelledby="draft-notes"
          className="flex flex-col gap-2 rounded-lg border p-4"
        >
          <h3 id="draft-notes" className="text-base font-semibold">
            Notes on this draft
          </h3>
          {draft.claims.length > 0 ? (
            <p className="text-sm">Skills taken from your resume: {draft.claims.join(", ")}.</p>
          ) : null}
          {draft.achievements.length > 0 ? (
            <p className="text-sm">
              Achievements quoted from your resume: {draft.achievements.join("; ")}.
            </p>
          ) : null}
          <ul className="text-muted-foreground list-disc space-y-1 pl-5 text-sm">
            {draft.notes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </section>
      ) : null}

      <div className="border-border flex flex-wrap items-center gap-3 border-t pt-4">
        {confirmingDelete ? (
          <>
            <span className="text-sm">Delete this letter? This cannot be undone.</span>
            <Button variant="danger" size="sm" onClick={remove} loading={busy === "delete"}>
              Yes, delete
            </Button>
            <Button variant="ghost" size="sm" onClick={() => setConfirmingDelete(false)}>
              Keep it
            </Button>
          </>
        ) : (
          <Button variant="ghost" size="sm" onClick={() => setConfirmingDelete(true)}>
            Delete letter
          </Button>
        )}
      </div>
    </div>
  );
}

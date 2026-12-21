"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Textarea } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { resumeEditorApi } from "@/services/resume-editor-api";
import type { EditableVersion } from "@/types/resume-editor";

/**
 * Plain-text editor for the latest version. Saving appends a new version (manual_edit);
 * the original version is kept. No visual templates (FR-503).
 */
export function ResumeTextEditor({ resumeId }: { resumeId: string }) {
  const [latest, setLatest] = useState<EditableVersion | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [loaded, setLoaded] = useState(false);

  useEffect(() => {
    let active = true;
    resumeEditorApi
      .versions(resumeId)
      .then((rows) => {
        if (active) setLatest(rows[0] ?? null);
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "Could not load the resume text."));
      })
      .finally(() => {
        if (active) setLoaded(true);
      });
    return () => {
      active = false;
    };
  }, [resumeId]);

  return (
    <Card>
      <CardHeader>
        <CardTitle>Edit text</CardTitle>
        <CardDescription>
          Change the plain text of your latest version. Saving adds a new version; the original
          stays in your history.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {loadError ? <ErrorState description={loadError} /> : null}
        {!loadError && !loaded ? <Skeleton className="h-48 w-full" /> : null}
        {loaded && !loadError && !latest ? (
          <p className="text-muted-foreground text-sm">
            This resume has no text version to edit yet.
          </p>
        ) : null}
        {latest ? (
          <EditForm key={resumeId} resumeId={resumeId} latest={latest} onSaved={setLatest} />
        ) : null}
      </CardContent>
    </Card>
  );
}

function EditForm({
  resumeId,
  latest,
  onSaved,
}: {
  resumeId: string;
  latest: EditableVersion;
  onSaved: (version: EditableVersion) => void;
}) {
  const [text, setText] = useState(latest.content_text);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const changed = text !== latest.content_text;
  const blank = text.trim().length === 0;

  async function save() {
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      const created = await resumeEditorApi.saveEdit(resumeId, text);
      onSaved(created);
      setMessage(`Saved as version ${created.version_number}.`);
    } catch (err) {
      setError(errorMessage(err, "Could not save your edit. Try again."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="flex flex-col gap-4">
      <Field id="resume-text" label="Resume text" hint="Plain text, one line per bullet.">
        {(props) => (
          <Textarea
            {...props}
            rows={14}
            value={text}
            onChange={(e) => setText(e.target.value)}
            className="font-mono text-sm"
          />
        )}
      </Field>
      {error ? (
        <p role="alert" className="text-error-text text-sm">
          {error}
        </p>
      ) : null}
      {message ? (
        <p role="status" className="text-sm">
          {message}
        </p>
      ) : null}
      <div>
        <Button
          type="button"
          loading={saving}
          disabled={!changed || blank}
          onClick={() => void save()}
        >
          Save as new version
        </Button>
      </div>
    </div>
  );
}

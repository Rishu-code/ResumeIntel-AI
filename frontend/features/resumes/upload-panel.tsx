"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Progress } from "@/components/ui/feedback-primitives";
import { ResumeUpload } from "@/components/upload/resume-upload";
import { STATUS_LABELS, resumeErrorMessage, warningLabel } from "@/features/resumes/labels";
import { useParseJob } from "@/features/resumes/use-parse-job";
import { resumesApi, uploadResume } from "@/services/resumes-api";
import type { UploadResult } from "@/types/resumes";

/** Upload, live progress, then parse status. Calls onFinished once the parse has ended. */
export function ResumeUploadPanel({ onFinished }: { onFinished?: () => void }) {
  const [uploadPercent, setUploadPercent] = useState<number | null>(null);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResult | null>(null);
  const job = useParseJob(result?.job.id ?? null, result?.job ?? null);

  const finished = job?.status === "succeeded" || job?.status === "failed";
  useEffect(() => {
    if (finished && onFinished) onFinished();
    // onFinished is intentionally left out: only the parse ending should trigger it.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [finished, result?.job.id]);

  async function handleFile(file: File) {
    setError(null);
    setResult(null);
    setUploading(true);
    setUploadPercent(0);
    try {
      const uploaded = await uploadResume(file, { onProgress: setUploadPercent });
      setResult(uploaded);
    } catch (caught) {
      setError(resumeErrorMessage(caught));
    } finally {
      setUploading(false);
      setUploadPercent(null);
    }
  }

  async function retry() {
    if (!result) return;
    try {
      const job = await resumesApi.parse(result.resume.id);
      setResult({ ...result, job });
    } catch (caught) {
      setError(resumeErrorMessage(caught));
    }
  }

  const current = job ?? result?.job ?? null;

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload a resume</CardTitle>
        <CardDescription>
          Your file is stored privately, read once to extract its text, and removed when you delete
          the resume.
        </CardDescription>
      </CardHeader>
      <CardContent className="grid gap-4">
        <ResumeUpload
          onFileAccepted={handleFile}
          disabled={uploading || (current !== null && !finished)}
          hint="PDF, DOCX or TXT, up to 5 MB. Stored privately."
        />

        {uploading && uploadPercent !== null ? (
          <Progress value={uploadPercent} label="Uploading" />
        ) : null}

        {error ? (
          <p role="alert" className="text-error-text text-sm font-medium">
            {error}
          </p>
        ) : null}

        {current ? (
          <div className="grid gap-3" aria-live="polite">
            <p className="text-sm">
              Status: <strong>{STATUS_LABELS[current.status]}</strong>
            </p>
            {current.status === "queued" || current.status === "running" ? (
              <Progress value={current.progress} label="Parsing" />
            ) : null}
            {current.status === "succeeded" && result ? (
              <p className="text-sm">
                <Link
                  href={`/dashboard/resumes/${result.resume.id}`}
                  className="text-primary font-semibold underline underline-offset-4"
                >
                  Review the parsed result
                </Link>
              </p>
            ) : null}
            {current.status === "failed" ? (
              <div className="grid gap-2">
                <p role="alert" className="text-error-text text-sm">
                  {current.error_message || warningLabel(current.error_code)}
                </p>
                {current.error_code === "queue_unavailable" ||
                current.error_code === "parse_failed" ? (
                  <Button variant="secondary" size="sm" onClick={retry} className="w-fit">
                    Try parsing again
                  </Button>
                ) : null}
              </div>
            ) : null}
          </div>
        ) : null}
      </CardContent>
    </Card>
  );
}

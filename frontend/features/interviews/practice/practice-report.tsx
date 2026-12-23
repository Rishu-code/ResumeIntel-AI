"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Badge, EmptyState, ErrorState, Skeleton } from "@/components/ui/feedback-primitives";
import { errorMessage } from "@/lib/error-message";
import { interviewPracticeApi } from "@/services/interview-practice-api";
import { DIMENSION_LABEL, type PracticeReport as Report } from "@/types/interview-practice";

/** Summary and per-question transcript for a practice interview, with transcript deletion. */
export function PracticeReport({
  sessionId,
  onStartNew,
}: {
  sessionId: string;
  onStartNew: () => void;
}) {
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [confirming, setConfirming] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let active = true;
    interviewPracticeApi
      .feedback(sessionId)
      .then((data) => {
        if (active) setReport(data);
      })
      .catch((err: unknown) => {
        if (active) setError(errorMessage(err, "Your feedback could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, [sessionId]);

  async function deleteTranscript() {
    setDeleting(true);
    setError(null);
    try {
      await interviewPracticeApi.deleteTranscript(sessionId);
      setReport(await interviewPracticeApi.feedback(sessionId));
      setConfirming(false);
    } catch (err) {
      setError(errorMessage(err, "The transcript could not be deleted. Try again."));
    } finally {
      setDeleting(false);
    }
  }

  if (error && !report) return <ErrorState description={error} />;
  if (!report) return <Skeleton className="h-64 w-full" />;

  const dimensions = Object.entries(report.dimensions).filter(([, v]) => v !== null);

  return (
    <div className="flex flex-col gap-6">
      <section aria-labelledby="report-heading" className="flex flex-col gap-3">
        <h2 id="report-heading" className="text-lg font-semibold">
          Your feedback
        </h2>
        <p className="text-muted-foreground text-sm">{report.disclaimer}</p>
        <div className="flex flex-wrap gap-2 text-sm">
          <Badge tone="primary">
            Average {report.average_score === null ? "not available" : `${report.average_score}/10`}
          </Badge>
          <Badge tone="neutral">
            Answered {report.answered} of {report.questions_total}
          </Badge>
          {report.transcript_deleted ? <Badge tone="warning">Transcript deleted</Badge> : null}
        </div>
        {dimensions.length > 0 ? (
          <dl className="grid gap-2 sm:grid-cols-2">
            {dimensions.map(([name, value]) => (
              <div key={name} className="flex justify-between gap-3 text-sm">
                <dt>{DIMENSION_LABEL[name] ?? name}</dt>
                <dd className="font-medium">{Math.round((value ?? 0) * 100)}%</dd>
              </div>
            ))}
          </dl>
        ) : null}
        {report.next_step ? (
          <p className="text-sm">
            <span className="font-semibold">Next step: </span>
            {report.next_step}
          </p>
        ) : null}
      </section>

      <ol className="flex flex-col gap-4">
        {report.items.map((item) => (
          <li
            key={`${item.position}-${item.question}`}
            className="border-border rounded-lg border p-4"
          >
            <p className="text-sm font-semibold">
              {item.position}. {item.question}
              {item.is_follow_up ? " (follow-up)" : ""}
            </p>
            {!item.answered ? (
              <p className="text-muted-foreground mt-2 text-sm">
                {report.transcript_deleted ? "Transcript deleted." : "Not answered."}
              </p>
            ) : (
              <div className="mt-2 flex flex-col gap-2 text-sm">
                <p>
                  <span className="font-medium">Score: </span>
                  {item.score}/10
                  {item.timed_out ? " (over the time limit)" : ""}
                </p>
                <blockquote className="bg-muted/40 rounded p-2 whitespace-pre-wrap">
                  {item.transcript}
                </blockquote>
                {item.improvements.length > 0 ? (
                  <ul className="list-disc pl-5">
                    {item.improvements.map((line) => (
                      <li key={line}>{line}</li>
                    ))}
                  </ul>
                ) : null}
                {item.outline ? (
                  <details>
                    <summary className="cursor-pointer font-medium">
                      Improved answer outline
                    </summary>
                    <ol className="mt-2 list-decimal pl-5">
                      {item.outline.map((step) => (
                        <li key={step}>{step}</li>
                      ))}
                    </ol>
                  </details>
                ) : null}
              </div>
            )}
          </li>
        ))}
      </ol>

      <section
        aria-labelledby="delete-heading"
        className="border-border flex flex-col gap-3 rounded-lg border p-4"
      >
        <h3 id="delete-heading" className="text-sm font-semibold">
          Delete your transcript
        </h3>
        <p className="text-muted-foreground text-sm">
          Deleting removes this interview&apos;s answers, feedback and generated questions. The
          record that a practice happened stays in your history, without text or scores.
        </p>
        {!report.transcript_deleted ? (
          confirming ? (
            <div className="flex flex-wrap gap-3">
              <Button variant="danger" loading={deleting} onClick={() => void deleteTranscript()}>
                Yes, delete everything for this interview
              </Button>
              <Button variant="outline" onClick={() => setConfirming(false)}>
                Cancel
              </Button>
            </div>
          ) : (
            <div>
              <Button variant="outline" onClick={() => setConfirming(true)}>
                Delete transcript
              </Button>
            </div>
          )
        ) : null}
        {error && report ? (
          <p role="alert" className="text-error-text text-sm">
            {error}
          </p>
        ) : null}
      </section>

      <div>
        <Button onClick={onStartNew}>Start a new interview</Button>
      </div>
      {report.items.length === 0 ? (
        <EmptyState title="No questions" description="This interview has no questions." />
      ) : null}
    </div>
  );
}

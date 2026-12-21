"use client";

import Link from "next/link";
import { useId, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Field, Textarea } from "@/components/ui/form";
import { MAX_RESUME_CHARS, submitFirstScore, type FirstScoreResult } from "@/services/guest-api";
import { ApiError } from "@/types/api";

const CATEGORY_LABELS: Record<string, string> = {
  ats_compatibility: "ATS compatibility",
  skills: "Skills",
  experience: "Experience",
  keywords: "Keywords",
  achievements: "Achievements",
  formatting: "Formatting",
  grammar: "Grammar",
  completeness: "Completeness",
};

const RATE_LIMIT_MESSAGE =
  "You have reached today's limit for first checks. Create a free account to continue.";
const FAILED_MESSAGE = "We could not score this text. Check that it is a resume and try again.";

type Phase = "idle" | "submitting" | "done" | "error";

/** Paste-and-score form for the anonymous first score (FR-702). Shows the limited result only. */
export function FirstScoreForm() {
  const id = useId();
  const [text, setText] = useState("");
  const [phase, setPhase] = useState<Phase>("idle");
  const [result, setResult] = useState<FirstScoreResult | null>(null);
  const [message, setMessage] = useState<string | null>(null);

  const trimmed = text.trim();
  const tooLong = text.length > MAX_RESUME_CHARS;

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!trimmed || tooLong) return;
    setPhase("submitting");
    setMessage(null);
    setResult(null);
    try {
      const analysis = await submitFirstScore(trimmed);
      if (analysis.status === "completed" && typeof analysis.result.overall === "number") {
        setResult(analysis.result as FirstScoreResult);
        setPhase("done");
      } else {
        setMessage(FAILED_MESSAGE);
        setPhase("error");
      }
    } catch (error) {
      setMessage(
        error instanceof ApiError && error.status === 429
          ? RATE_LIMIT_MESSAGE
          : error instanceof ApiError
            ? error.message
            : FAILED_MESSAGE,
      );
      setPhase("error");
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <form onSubmit={onSubmit} className="flex flex-col gap-4" noValidate>
        <Field
          id={`${id}-resume`}
          label="Paste your resume text"
          hint={`${text.length.toLocaleString()} of ${MAX_RESUME_CHARS.toLocaleString()} characters. Text is kept for up to 24 hours.`}
          error={tooLong ? "This text is too long. Shorten it to 20,000 characters." : undefined}
        >
          {(props) => (
            <Textarea
              {...props}
              rows={10}
              value={text}
              onChange={(event) => setText(event.target.value)}
              placeholder="Paste the text of your resume here."
            />
          )}
        </Field>
        <div>
          <Button
            type="submit"
            loading={phase === "submitting"}
            disabled={!trimmed || tooLong || phase === "submitting"}
          >
            Get my first score
          </Button>
        </div>
      </form>

      <div role="status" aria-live="polite" className="flex flex-col gap-4">
        {message ? (
          <p className="text-error-text text-sm font-medium">
            {message}{" "}
            {phase === "error" && message === RATE_LIMIT_MESSAGE ? (
              <Link className="underline" href="/register">
                Create an account
              </Link>
            ) : null}
          </p>
        ) : null}

        {result ? (
          <section
            aria-labelledby={`${id}-result`}
            className="border-border flex flex-col gap-4 rounded-xl border p-5"
          >
            <h3 id={`${id}-result`} className="text-lg font-semibold">
              Your first estimate
            </h3>
            <p>
              <span className="text-2xl font-bold">{result.overall}</span>
              <span className="text-muted-foreground"> out of 100 (estimate)</span>
            </p>
            <p className="text-muted-foreground text-sm">
              Coverage: {result.confidence}% of the checks could run on this text. Issues found:{" "}
              {result.issue_count}.
            </p>
            {result.top_issues.length > 0 ? (
              <div>
                <h4 className="font-medium">The two most important issues</h4>
                <ul className="text-muted-foreground mt-2 list-disc space-y-1 pl-5 text-sm">
                  {result.top_issues.map((issue) => (
                    <li key={`${issue.category}-${issue.message}`}>
                      <span className="text-foreground font-medium">
                        {CATEGORY_LABELS[issue.category] ?? issue.category}:
                      </span>{" "}
                      {issue.message}
                    </li>
                  ))}
                </ul>
              </div>
            ) : null}
            <div>
              <h4 className="font-medium">To see the rest, create an account</h4>
              <ul className="text-muted-foreground mt-2 list-disc space-y-1 pl-5 text-sm">
                {result.locked.map((feature) => (
                  <li key={feature}>{feature}</li>
                ))}
              </ul>
              <Link className="mt-3 inline-block text-sm underline" href="/register">
                Create a free account
              </Link>
            </div>
            <p className="text-muted-foreground text-xs">{result.disclaimer}</p>
          </section>
        ) : null}
      </div>
    </div>
  );
}

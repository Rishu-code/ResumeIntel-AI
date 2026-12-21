"use client";

import { useEffect, useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Badge, ErrorState, Progress, Skeleton } from "@/components/ui/feedback-primitives";
import { Field, Textarea } from "@/components/ui/form";
import { errorMessage } from "@/lib/error-message";
import { interviewsApi } from "@/services/interviews-api";
import type {
  InterviewAnswer,
  InterviewFeedback,
  InterviewQuestion,
  InterviewSession,
  SessionSummary,
} from "@/types/interviews";

const DIMENSION_LABEL: Record<string, string> = {
  structure: "Structure",
  relevance: "Relevance",
  specifics: "Specifics",
  length: "Length",
};

interface LoadedState {
  questions: InterviewQuestion[];
  answerByQuestion: Map<string, InterviewAnswer>;
  feedbackByAnswer: Map<string, InterviewFeedback>;
  summary: SessionSummary;
}

async function loadState(sessionId: string): Promise<LoadedState> {
  const [questions, answers, feedback, summary] = await Promise.all([
    interviewsApi.questions(sessionId),
    interviewsApi.answers(),
    interviewsApi.feedback(),
    interviewsApi.summary(sessionId),
  ]);
  const questionIds = new Set(questions.map((q) => q.id));
  const answerByQuestion = new Map<string, InterviewAnswer>();
  for (const answer of answers) {
    if (questionIds.has(answer.question)) answerByQuestion.set(answer.question, answer);
  }
  const feedbackByAnswer = new Map<string, InterviewFeedback>();
  for (const item of feedback) feedbackByAnswer.set(item.answer, item);
  return { questions, answerByQuestion, feedbackByAnswer, summary };
}

/** One session: start it, generate questions, answer them, then see the summary. */
export function SessionDetail({
  session,
  onSessionChanged,
}: {
  session: InterviewSession;
  onSessionChanged: (updated: InterviewSession) => void;
}) {
  const [state, setState] = useState<LoadedState | null>(null);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  async function reload(): Promise<LoadedState | null> {
    try {
      const next = await loadState(session.id);
      setState(next);
      setLoadError(null);
      return next;
    } catch (err: unknown) {
      setLoadError(errorMessage(err, "The session could not be loaded."));
      return null;
    }
  }

  useEffect(() => {
    let active = true;
    loadState(session.id)
      .then((next) => {
        if (active) setState(next);
      })
      .catch((err: unknown) => {
        if (active) setLoadError(errorMessage(err, "The session could not be loaded."));
      });
    return () => {
      active = false;
    };
  }, [session.id]);

  async function run(label: string, action: () => Promise<void>) {
    setBusy(label);
    setActionError(null);
    try {
      await action();
    } catch (err: unknown) {
      setActionError(errorMessage(err, "That action could not be completed."));
    } finally {
      setBusy(null);
    }
  }

  function start() {
    return run("start", async () => {
      onSessionChanged(await interviewsApi.startSession(session.id));
      await reload();
    });
  }

  function generate() {
    return run("generate", async () => {
      await interviewsApi.generateQuestions(session.id, 8);
      const next = await reload();
      if (next) onSessionChanged({ ...session, question_count: next.questions.length });
    });
  }

  function complete() {
    return run("complete", async () => {
      onSessionChanged(await interviewsApi.completeSession(session.id));
      await reload();
    });
  }

  if (loadError) return <ErrorState description={loadError} />;
  if (!state) return <Skeleton className="h-64 w-full" />;

  const canAnswer = session.status === "in_progress";
  const canComplete = session.status === "in_progress" && state.questions.length > 0;

  return (
    <div className="flex flex-col gap-8">
      <div className="flex flex-wrap gap-3">
        {session.status === "planned" ? (
          <Button onClick={start} loading={busy === "start"}>
            Start session
          </Button>
        ) : null}
        {session.status !== "completed" ? (
          <Button variant="outline" onClick={generate} loading={busy === "generate"}>
            Generate questions
          </Button>
        ) : null}
        {canComplete ? (
          <Button variant="ghost" onClick={complete} loading={busy === "complete"}>
            Finish session
          </Button>
        ) : null}
      </div>
      {actionError ? <ErrorState description={actionError} /> : null}

      {state.questions.length === 0 ? (
        <p className="text-muted-foreground text-sm">
          No questions yet. Generate questions to start the session.
        </p>
      ) : (
        <ol className="flex flex-col gap-6">
          {state.questions.map((question) => {
            const answer = state.answerByQuestion.get(question.id) ?? null;
            const feedback = answer ? (state.feedbackByAnswer.get(answer.id) ?? null) : null;
            return (
              <QuestionItem
                key={question.id}
                question={question}
                answer={answer}
                feedback={feedback}
                canAnswer={canAnswer}
                onSubmitted={reload}
              />
            );
          })}
        </ol>
      )}

      <SummaryView summary={state.summary} />
    </div>
  );
}

function QuestionItem({
  question,
  answer,
  feedback,
  canAnswer,
  onSubmitted,
}: {
  question: InterviewQuestion;
  answer: InterviewAnswer | null;
  feedback: InterviewFeedback | null;
  canAnswer: boolean;
  onSubmitted: () => Promise<LoadedState | null>;
}) {
  const [text, setText] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await interviewsApi.submitAnswer(question.id, text.trim());
      setText("");
      await onSubmitted();
    } catch (err: unknown) {
      setError(errorMessage(err, "Your answer could not be saved."));
    } finally {
      setSaving(false);
    }
  }

  return (
    <li className="border-border flex flex-col gap-3 rounded-lg border p-4">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-muted-foreground text-xs">Question {question.position}</span>
        <Badge tone="neutral" className="capitalize">
          {question.category}
        </Badge>
      </div>
      <p className="font-medium">{question.text}</p>

      {answer ? (
        <div className="bg-muted/40 flex flex-col gap-3 rounded-md p-3">
          <p className="text-sm whitespace-pre-line">{answer.text}</p>
          <p className="text-muted-foreground text-xs">{answer.word_count} words</p>
          {feedback ? (
            <FeedbackView feedback={feedback} />
          ) : (
            <p className="text-sm">No feedback yet.</p>
          )}
        </div>
      ) : canAnswer ? (
        <form onSubmit={onSubmit} className="flex flex-col gap-3" noValidate>
          <Field
            id={`answer-${question.id}`}
            label="Your answer"
            hint="Answer in your own words, as you would in the interview."
          >
            {(props) => (
              <Textarea
                {...props}
                value={text}
                maxLength={4000}
                onChange={(e) => setText(e.target.value)}
              />
            )}
          </Field>
          {error ? <ErrorState description={error} /> : null}
          <div>
            <Button type="submit" variant="outline" loading={saving} disabled={!text.trim()}>
              Submit answer
            </Button>
          </div>
        </form>
      ) : (
        <p className="text-muted-foreground text-sm">Start the session to answer this question.</p>
      )}
    </li>
  );
}

function FeedbackView({ feedback }: { feedback: InterviewFeedback }) {
  const dimensions = feedback.breakdown.dimensions ?? {};
  return (
    <div className="flex flex-col gap-3">
      <p className="text-sm font-semibold">
        Score {feedback.score} out of 10 (rubric {feedback.rubric_version})
      </p>
      <div className="grid gap-3 sm:grid-cols-2">
        {Object.entries(dimensions).map(([name, value]) => (
          <Progress
            key={name}
            label={DIMENSION_LABEL[name] ?? name}
            value={value * 100}
            tone="primary"
          />
        ))}
      </div>
      {feedback.strengths.length > 0 ? (
        <div>
          <p className="text-sm font-medium">Strengths</p>
          <ul className="text-muted-foreground list-disc pl-5 text-sm">
            {feedback.strengths.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
      {feedback.improvements.length > 0 ? (
        <div>
          <p className="text-sm font-medium">To improve</p>
          <ul className="text-muted-foreground list-disc pl-5 text-sm">
            {feedback.improvements.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>
        </div>
      ) : null}
    </div>
  );
}

function SummaryView({ summary }: { summary: SessionSummary }) {
  return (
    <section
      aria-labelledby="session-summary"
      className="border-border flex flex-col gap-4 rounded-lg border p-4"
    >
      <h3 id="session-summary" className="text-base font-semibold">
        Session summary
      </h3>
      <p className="text-sm">
        Answered {summary.answered} of {summary.questions_total}.{" "}
        {summary.average_score !== null
          ? `Average score ${summary.average_score} out of 10.`
          : "No scores yet."}
      </p>
      {Object.entries(summary.dimensions).map(([name, value]) => (
        <Progress
          key={name}
          label={DIMENSION_LABEL[name] ?? name}
          value={value * 100}
          tone="primary"
        />
      ))}
      {summary.next_step ? <p className="text-sm">{summary.next_step}</p> : null}
      <p className="text-muted-foreground text-xs">
        {summary.disclaimer} Rubric {summary.rubric_version}.
      </p>
    </section>
  );
}

"use client";

import { useEffect, useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/feedback-primitives";
import { Field, Textarea } from "@/components/ui/form";
import { ApiError } from "@/types/api";
import { FeedbackCard } from "@/features/interviews/practice/feedback-card";
import {
  appendTranscript,
  canListen,
  canSpeak,
  getRecognizerConstructor,
  speak,
  stopSpeaking,
  type RecognizerLike,
} from "@/lib/speech";
import { errorMessage } from "@/lib/error-message";
import { interviewPracticeApi } from "@/services/interview-practice-api";
import {
  INTERVIEW_TYPE_LABEL,
  type AnswerResult,
  type PracticeState,
} from "@/types/interview-practice";

const RECOVERABLE = new Set(["already_answered", "not_current_question"]);

function formatSeconds(total: number): string {
  const minutes = Math.floor(total / 60);
  const seconds = total % 60;
  return `${minutes}:${seconds.toString().padStart(2, "0")}`;
}

/**
 * The live interview. The server holds the state: the page only shows what the server returns, so
 * a reload or a second tab shows the same question. A repeated or out-of-order answer is refused
 * by the server, and the page reloads the state instead of showing a stale question.
 */
export function PracticeSession({
  state: initial,
  onState,
  onFinished,
  onLeave,
}: {
  state: PracticeState;
  onState: (state: PracticeState) => void;
  onFinished: () => void;
  onLeave: () => void;
}) {
  const [state, setState] = useState(initial);
  const [draft, setDraft] = useState("");
  const [usedVoice, setUsedVoice] = useState(false);
  // Seconds spent on the current question. Stored with the question id, so it starts at zero
  // again whenever the question changes, without an effect that resets state.
  const [timing, setTiming] = useState({ questionId: state.current_question_id, seconds: 0 });
  const [submitting, setSubmitting] = useState(false);
  const [completing, setCompleting] = useState(false);
  const [listening, setListening] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [lastResult, setLastResult] = useState<{ question: string; result: AnswerResult } | null>(
    null,
  );
  const recognizer = useRef<RecognizerLike | null>(null);

  const current = state.questions.find((q) => q.id === state.current_question_id) ?? null;
  const answeredCount = state.answered;
  const showingFeedback = lastResult !== null;
  const currentId = state.current_question_id;
  const elapsed = timing.questionId === currentId ? timing.seconds : 0;

  // Timer: counts up for each question and never stops. Over the limit it shows "Time is up", but
  // the answer can still be saved, and the server records the time taken.
  useEffect(() => {
    if (showingFeedback || !currentId) return undefined;
    const timer = window.setInterval(() => {
      setTiming((t) => ({
        questionId: currentId,
        seconds: (t.questionId === currentId ? t.seconds : 0) + 1,
      }));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [currentId, showingFeedback]);

  useEffect(() => {
    return () => {
      recognizer.current?.stop();
      stopSpeaking();
    };
  }, []);

  const remaining = Math.max(0, state.time_limit_seconds - elapsed);

  function reloadState() {
    return interviewPracticeApi.state(state.id).then((fresh) => {
      setState(fresh);
      onState(fresh);
    });
  }

  function startListening() {
    const Ctor = getRecognizerConstructor();
    if (!Ctor) return;
    const instance = new Ctor();
    instance.lang =
      typeof navigator !== "undefined" && navigator.language ? navigator.language : "en-US";
    instance.continuous = true;
    instance.interimResults = false;
    instance.onresult = (event) => {
      setDraft((text) => appendTranscript(text, event));
      setUsedVoice(true);
    };
    instance.onerror = (event) => {
      setNotice(`Voice input stopped (${event.error}). You can type your answer instead.`);
      setListening(false);
    };
    instance.onend = () => setListening(false);
    recognizer.current = instance;
    instance.start();
    setListening(true);
    setNotice(null);
  }

  function stopListening() {
    recognizer.current?.stop();
    setListening(false);
  }

  async function submit() {
    if (!current || submitting) return;
    const text = draft.trim();
    if (!text) return;
    setSubmitting(true);
    setError(null);
    stopListening();
    try {
      const result = await interviewPracticeApi.answer(state.id, {
        question: current.id,
        text,
        elapsed_seconds: elapsed,
        input_mode: usedVoice ? "voice" : "text",
      });
      setLastResult({ question: current.text, result });
      setDraft("");
      setUsedVoice(false);
      setState(result.state);
      onState(result.state);
    } catch (err) {
      if (err instanceof ApiError && RECOVERABLE.has(err.code)) {
        setNotice(
          "Your answer was already saved, so the page has been refreshed to the current question.",
        );
        await reloadState().catch(() => undefined);
      } else if (err instanceof ApiError && err.code === "interview_completed") {
        onFinished();
      } else {
        setError(errorMessage(err, "Your answer could not be saved. Your text is still here."));
      }
    } finally {
      setSubmitting(false);
    }
  }

  async function finish() {
    setCompleting(true);
    setError(null);
    try {
      await interviewPracticeApi.complete(state.id);
      onFinished();
    } catch (err) {
      setError(errorMessage(err, "The interview could not be completed. Try again."));
    } finally {
      setCompleting(false);
    }
  }

  if (showingFeedback && lastResult) {
    const more = !lastResult.result.all_answered;
    return (
      <div className="flex flex-col gap-6">
        <FeedbackCard
          question={lastResult.question}
          feedback={lastResult.result.feedback}
          followUpAdded={lastResult.result.follow_up_added}
        />
        <div className="flex flex-wrap gap-3">
          {more ? (
            <Button onClick={() => setLastResult(null)}>Next question</Button>
          ) : (
            <Button onClick={() => void finish()} loading={completing}>
              Finish and see feedback
            </Button>
          )}
          <Button variant="outline" onClick={onLeave}>
            Save and leave
          </Button>
        </div>
        {error ? (
          <p role="alert" className="text-error-text text-sm">
            {error}
          </p>
        ) : null}
      </div>
    );
  }

  if (!current) {
    return (
      <div className="flex flex-col gap-4">
        <p className="text-sm">
          All questions are answered. Finish the interview to see your feedback.
        </p>
        <Button onClick={() => void finish()} loading={completing}>
          Finish and see feedback
        </Button>
      </div>
    );
  }

  const listenAvailable = state.voice_enabled && canListen();
  const speakAvailable = canSpeak();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge tone="primary">{INTERVIEW_TYPE_LABEL[state.interview_type]}</Badge>
        <Badge tone="neutral">Difficulty: {state.difficulty}</Badge>
        <span aria-live="polite" className="text-muted-foreground">
          Answered {answeredCount} of {state.total}
        </span>
      </div>

      <section aria-labelledby="question-heading" className="flex flex-col gap-3">
        <div className="flex flex-wrap items-center gap-2">
          <h3 id="question-heading" className="text-base font-semibold">
            Question {current.position}
            {current.is_follow_up ? " (follow-up)" : ""}
          </h3>
          <span
            aria-live="off"
            className={`text-sm tabular-nums ${remaining === 0 ? "text-error-text" : "text-muted-foreground"}`}
          >
            {remaining === 0
              ? `Time is up. You can still finish. Taken: ${formatSeconds(elapsed)}`
              : `Time left: ${formatSeconds(remaining)}`}
          </span>
        </div>
        <p className="text-base">{current.text}</p>
        {speakAvailable ? (
          <div className="flex gap-2">
            <Button variant="outline" size="sm" onClick={() => speak(current.text)}>
              Read question aloud
            </Button>
            <Button variant="ghost" size="sm" onClick={stopSpeaking}>
              Stop reading
            </Button>
          </div>
        ) : null}
      </section>

      <Field id="practice-answer" label="Your answer">
        {(props) => (
          <Textarea
            {...props}
            rows={7}
            maxLength={5000}
            value={draft}
            onChange={(event) => setDraft(event.target.value)}
            placeholder="Type your answer, or speak it if voice is on."
          />
        )}
      </Field>

      {state.voice_enabled ? (
        <div className="flex flex-wrap items-center gap-2">
          {listenAvailable ? (
            <Button
              variant={listening ? "danger" : "outline"}
              size="sm"
              aria-pressed={listening}
              onClick={listening ? stopListening : startListening}
            >
              {listening ? "Stop speaking" : "Speak my answer"}
            </Button>
          ) : (
            <p className="text-muted-foreground text-sm">
              Voice input is not available in this browser. Type your answer instead.
            </p>
          )}
          <Button
            variant="ghost"
            size="sm"
            onClick={() => {
              setDraft("");
              setUsedVoice(false);
            }}
          >
            Clear draft
          </Button>
          <p className="text-muted-foreground w-full text-xs">
            Spoken words appear as text you can edit. No audio is stored by ResumeIntel.
          </p>
        </div>
      ) : null}

      <div className="flex flex-wrap gap-3">
        <Button onClick={() => void submit()} loading={submitting} disabled={!draft.trim()}>
          Submit answer
        </Button>
        <Button variant="outline" onClick={onLeave}>
          Save and leave
        </Button>
      </div>

      {notice ? (
        <p role="status" className="text-sm">
          {notice}
        </p>
      ) : null}
      {error ? (
        <p role="alert" className="text-error-text text-sm">
          {error}
        </p>
      ) : null}
    </div>
  );
}

"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Field, Input, Select } from "@/components/ui/form";
import { JobPicker, VersionPicker } from "@/features/shared/pickers";
import { errorMessage } from "@/lib/error-message";
import { canListen, requestMicrophone, type MicStatus } from "@/lib/speech";
import { interviewPracticeApi } from "@/services/interview-practice-api";
import {
  INTERVIEW_TYPE_LABEL,
  type PracticeDifficulty,
  type PracticeInterviewType,
  type PracticeState,
} from "@/types/interview-practice";

const DIFFICULTY_NOTE: Record<PracticeDifficulty, string> = {
  easy: "5 questions, 3 minutes each, no follow-ups",
  medium: "7 questions, 2 minutes each, follow-ups when an answer is weak",
  hard: "9 questions, 90 seconds each, follow-ups when an answer is weak",
};

const MIC_MESSAGE: Record<MicStatus, string> = {
  granted:
    "Microphone permission granted. Audio is not recorded or stored. Speech is turned into text as you speak.",
  denied: "Microphone access was blocked. You can still type every answer.",
  unsupported: "This browser cannot ask for microphone access. Type your answers.",
  error: "The microphone could not be opened. You can still type every answer.",
};

/** Setup for a practice interview. Voice is optional and needs an explicit consent tick. */
export function PracticeSetup({ onStarted }: { onStarted: (state: PracticeState) => void }) {
  const [roleTitle, setRoleTitle] = useState("");
  const [interviewType, setInterviewType] = useState<PracticeInterviewType>("behavioral");
  const [difficulty, setDifficulty] = useState<PracticeDifficulty>("medium");
  const [jobId, setJobId] = useState("");
  const [resumeId, setResumeId] = useState("");
  const [versionId, setVersionId] = useState("");
  const [voice, setVoice] = useState(false);
  const [consent, setConsent] = useState(false);
  const [mic, setMic] = useState<MicStatus | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const voiceBlocked = voice && !consent;
  const canStart = !submitting && !voiceBlocked && (roleTitle.trim() !== "" || jobId !== "");

  async function askForMicrophone() {
    setMic(await requestMicrophone());
  }

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!canStart) return;
    setSubmitting(true);
    setError(null);
    try {
      const state = await interviewPracticeApi.start({
        role_title: roleTitle.trim(),
        interview_type: interviewType,
        difficulty,
        job: jobId || null,
        resume_version: versionId || null,
        voice,
        voice_consent: voice && consent,
      });
      onStarted(state);
    } catch (err) {
      setError(
        errorMessage(err, "The interview could not start. Check your choices and try again."),
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={submit} noValidate className="flex flex-col gap-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field id="practice-role" label="Role title" hint="Leave blank to use the job's title.">
          {(props) => (
            <Input
              {...props}
              maxLength={120}
              value={roleTitle}
              onChange={(e) => setRoleTitle(e.target.value)}
            />
          )}
        </Field>
        <Field id="practice-type" label="Interview type">
          {(props) => (
            <Select
              {...props}
              value={interviewType}
              onChange={(e) => setInterviewType(e.target.value as PracticeInterviewType)}
            >
              {(Object.keys(INTERVIEW_TYPE_LABEL) as PracticeInterviewType[]).map((type) => (
                <option key={type} value={type}>
                  {INTERVIEW_TYPE_LABEL[type]}
                </option>
              ))}
            </Select>
          )}
        </Field>
        <Field id="practice-difficulty" label="Difficulty" hint={DIFFICULTY_NOTE[difficulty]}>
          {(props) => (
            <Select
              {...props}
              value={difficulty}
              onChange={(e) => setDifficulty(e.target.value as PracticeDifficulty)}
            >
              <option value="easy">Easy</option>
              <option value="medium">Medium</option>
              <option value="hard">Hard</option>
            </Select>
          )}
        </Field>
        <JobPicker id="practice-job" label="Job (optional)" value={jobId} onChange={setJobId} />
      </div>

      <VersionPicker
        id="practice-version"
        label="Resume version (optional)"
        value={versionId}
        onChange={setVersionId}
        resumeId={resumeId}
        onResumeChange={setResumeId}
      />

      <fieldset className="border-border flex flex-col gap-3 rounded-lg border p-4">
        <legend className="px-1 text-sm font-semibold">Voice (optional)</legend>
        <label className="flex items-start gap-2 text-sm">
          <input
            type="checkbox"
            checked={voice}
            onChange={(e) => setVoice(e.target.checked)}
            className="mt-1"
          />
          <span>Use my microphone to answer by voice. I can type instead at any time.</span>
        </label>

        {voice ? (
          <div className="flex flex-col gap-3 text-sm">
            <p className="text-muted-foreground">
              Your spoken words are turned into text in your browser. In some browsers, the
              browser&apos;s own speech service receives the audio. ResumeIntel does not receive or
              store audio. Only the text transcript is stored, until you delete it.
            </p>
            <p className="text-muted-foreground">
              Voice is used only to transcribe words. ResumeIntel does not infer personality,
              honesty, emotion or intelligence from your voice or face.
            </p>
            <label className="flex items-start gap-2">
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => setConsent(e.target.checked)}
                className="mt-1"
                aria-describedby="consent-note"
              />
              <span>I agree to voice answers being turned into text as described above.</span>
            </label>
            <p id="consent-note" className="sr-only">
              Consent is required before a voice interview can start.
            </p>
            {canListen() ? (
              <div className="flex flex-wrap items-center gap-3">
                <Button variant="outline" size="sm" onClick={() => void askForMicrophone()}>
                  Allow microphone
                </Button>
                {mic ? <span role="status">{MIC_MESSAGE[mic]}</span> : null}
              </div>
            ) : (
              <p role="status" className="text-muted-foreground">
                Voice input is not available in this browser. You will type your answers.
              </p>
            )}
            {voiceBlocked ? (
              <p role="alert" className="text-error-text">
                Tick the consent box to start a voice interview, or untick voice.
              </p>
            ) : null}
          </div>
        ) : null}
      </fieldset>

      {!roleTitle.trim() && !jobId ? (
        <p className="text-muted-foreground text-sm">Give a role title or choose a job to start.</p>
      ) : null}
      {error ? (
        <p role="alert" className="text-error-text text-sm">
          {error}
        </p>
      ) : null}
      <div>
        <Button type="submit" disabled={!canStart} loading={submitting}>
          Start interview
        </Button>
      </div>
    </form>
  );
}

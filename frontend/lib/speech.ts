/**
 * Browser speech helpers for optional voice practice.
 *
 * - Speech to text uses the browser's SpeechRecognition API, when it exists. In some browsers the
 *   browser sends the audio to its own speech service. ResumeIntel does not receive that audio.
 * - Text to speech uses speechSynthesis, which runs on the device.
 * - Microphone permission is requested with getUserMedia and the stream is stopped at once. Audio
 *   is never recorded or stored by this code.
 */

export type MicStatus = "granted" | "denied" | "unsupported" | "error";

export interface RecognitionResult {
  0: { transcript: string };
  isFinal: boolean;
  length: number;
}

export interface RecognitionEvent {
  resultIndex: number;
  results: ArrayLike<RecognitionResult>;
}

export interface RecognizerLike {
  lang: string;
  continuous: boolean;
  interimResults: boolean;
  onresult: ((event: RecognitionEvent) => void) | null;
  onerror: ((event: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

type RecognizerConstructor = new () => RecognizerLike;

export function getRecognizerConstructor(
  scope: Record<string, unknown> | undefined = typeof window === "undefined"
    ? undefined
    : (window as unknown as Record<string, unknown>),
): RecognizerConstructor | null {
  if (!scope) return null;
  const ctor = (scope.SpeechRecognition ?? scope.webkitSpeechRecognition) as
    RecognizerConstructor | undefined;
  return ctor ?? null;
}

export function canListen(): boolean {
  return getRecognizerConstructor() !== null;
}

export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function speak(text: string): void {
  if (!canSpeak()) return;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  window.speechSynthesis.speak(utterance);
}

export function stopSpeaking(): void {
  if (canSpeak()) window.speechSynthesis.cancel();
}

/** Asks for microphone permission only. The stream is stopped at once and nothing is recorded. */
export async function requestMicrophone(): Promise<MicStatus> {
  if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
    return "unsupported";
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    stream.getTracks().forEach((track) => track.stop());
    return "granted";
  } catch (err) {
    const name = (err as { name?: string } | null)?.name;
    return name === "NotAllowedError" || name === "SecurityError" ? "denied" : "error";
  }
}

/** Joins the final speech results of one recognition event onto the text already typed. */
export function appendTranscript(current: string, event: RecognitionEvent): string {
  let added = "";
  for (let i = event.resultIndex; i < event.results.length; i += 1) {
    const result = event.results[i];
    if (result?.isFinal) added += result[0].transcript;
  }
  const clean = added.trim();
  if (!clean) return current;
  return current.trim() ? `${current.trim()} ${clean}` : clean;
}

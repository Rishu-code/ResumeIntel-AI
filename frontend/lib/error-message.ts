import { ApiError } from "@/types/api";

/** Human-readable text for a failed request. API errors carry the server's message. */
export function errorMessage(err: unknown, fallback: string): string {
  if (err instanceof ApiError) return err.message;
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}

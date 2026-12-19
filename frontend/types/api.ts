/**
 * Error envelope returned by the backend for every failed API call.
 * Mirrors backend/core/exceptions.py.
 */
export interface ApiErrorBody {
  error: {
    code: string;
    message: string;
    details: Record<string, unknown> | null;
    request_id: string | null;
  };
}

export class ApiError extends Error {
  readonly status: number;
  readonly code: string;
  readonly details: Record<string, unknown> | null;
  readonly requestId: string | null;

  constructor(status: number, body: ApiErrorBody["error"]) {
    super(body.message);
    this.name = "ApiError";
    this.status = status;
    this.code = body.code;
    this.details = body.details;
    this.requestId = body.request_id;
  }
}

export type HealthStatus = "ok" | "degraded" | "down";

export interface LivenessResponse {
  status: "ok";
  service: string;
  version: string;
}

export interface ReadinessCheck {
  status: "ok" | "error";
  latency_ms: number | null;
  error: string | null;
}

export interface ReadinessResponse {
  status: HealthStatus;
  checks: {
    database: ReadinessCheck;
    redis: ReadinessCheck;
  };
}

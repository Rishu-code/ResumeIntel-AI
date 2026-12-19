import {
  apiBaseUrl,
  apiRequest,
  csrfToken,
  unwrapEnvelope,
  CSRF_HEADER,
} from "@/services/api-client";
import type {
  ParseJob,
  ResumePreview,
  ResumeSummary,
  UploadResult,
  VersionSummary,
} from "@/types/resumes";
import { ApiError, type ApiErrorBody } from "@/types/api";

export const resumesApi = {
  list: () => apiRequest<ResumeSummary[]>("/resumes/"),

  get: (id: string) => apiRequest<ResumeSummary>(`/resumes/${id}/`),

  remove: (id: string) => apiRequest<null>(`/resumes/${id}/`, { method: "DELETE" }),

  parse: (id: string) => apiRequest<ParseJob>(`/resumes/${id}/parse/`, { method: "POST" }),

  preview: (id: string, versionId?: string) =>
    apiRequest<ResumePreview>(
      `/resumes/${id}/preview/${versionId ? `?version=${encodeURIComponent(versionId)}` : ""}`,
    ),

  versions: (id: string) => apiRequest<VersionSummary[]>(`/resumes/${id}/versions/`),

  job: (id: string) => apiRequest<ParseJob>(`/resume-parse-jobs/${id}/`),
};

export interface UploadOptions {
  title?: string;
  onProgress?: (percent: number) => void;
  signal?: AbortSignal;
}

/**
 * Uploads a resume with XMLHttpRequest, because fetch cannot report upload progress.
 * It sends the session cookie and the CSRF header, like every other unsafe request.
 */
export async function uploadResume(file: File, options: UploadOptions = {}): Promise<UploadResult> {
  const token = await csrfToken();
  const body = new FormData();
  body.append("file", file);
  if (options.title) body.append("title", options.title);

  return new Promise<UploadResult>((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open("POST", `${apiBaseUrl()}/resumes/upload/`);
    xhr.withCredentials = true;
    xhr.setRequestHeader("Accept", "application/json");
    if (token) xhr.setRequestHeader(CSRF_HEADER, token);

    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && options.onProgress) {
        options.onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.onload = () => {
      const payload = parseJson(xhr.responseText);
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(unwrapEnvelope<UploadResult>(payload));
        return;
      }
      reject(toApiError(xhr.status, payload));
    };
    xhr.onerror = () => {
      reject(new ApiError(0, networkError()));
    };
    xhr.onabort = () => {
      reject(new DOMException("Upload cancelled", "AbortError"));
    };
    options.signal?.addEventListener("abort", () => xhr.abort());
    xhr.send(body);
  });
}

function parseJson(text: string): unknown {
  try {
    return text ? (JSON.parse(text) as unknown) : null;
  } catch {
    return null;
  }
}

function networkError(): ApiErrorBody["error"] {
  return {
    code: "network_error",
    message: "We could not reach the server. Check your connection and try again.",
    details: null,
    request_id: null,
  };
}

function toApiError(status: number, payload: unknown): ApiError {
  if (typeof payload === "object" && payload !== null && "error" in payload) {
    return new ApiError(status, (payload as ApiErrorBody).error);
  }
  return new ApiError(status, {
    code: "http_error",
    message: `Upload failed with status ${status}`,
    details: null,
    request_id: null,
  });
}

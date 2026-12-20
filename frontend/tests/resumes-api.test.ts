import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { uploadResume } from "@/services/resumes-api";
import { ApiError } from "@/types/api";

/** Minimal XMLHttpRequest double. Tests drive progress and the final response by hand. */
class FakeXHR {
  static last: FakeXHR | undefined;
  method = "";
  url = "";
  withCredentials = false;
  headers: Record<string, string> = {};
  body: unknown = null;
  status = 0;
  responseText = "";
  upload: { onprogress?: (event: ProgressEvent) => void } = {};
  onload?: () => void;
  onerror?: () => void;
  onabort?: () => void;

  constructor() {
    FakeXHR.last = this;
  }
  open(method: string, url: string) {
    this.method = method;
    this.url = url;
  }
  setRequestHeader(name: string, value: string) {
    this.headers[name] = value;
  }
  send(body: unknown) {
    this.body = body;
  }
  abort() {
    this.onabort?.();
  }
}

beforeEach(() => {
  // Keep csrfToken() from making a real request: the cookie is always present in these tests.
  document.cookie = "csrftoken=token-123; path=/";
});

afterEach(() => {
  vi.unstubAllGlobals();
  FakeXHR.last = undefined;
  document.cookie = "csrftoken=; Max-Age=0; path=/";
});

async function waitForRequest(): Promise<FakeXHR> {
  await vi.waitFor(() => expect(FakeXHR.last).toBeDefined());
  return FakeXHR.last as FakeXHR;
}

describe("uploadResume", () => {
  it("posts multipart with the CSRF header, reports progress and unwraps the envelope", async () => {
    vi.stubGlobal("XMLHttpRequest", FakeXHR);
    document.cookie = "csrftoken=token-123; path=/";
    const onProgress = vi.fn();
    const file = new File(["Sample Candidate"], "cv.txt", { type: "text/plain" });

    const pending = uploadResume(file, { onProgress });
    const xhr = await waitForRequest();

    expect(xhr.method).toBe("POST");
    expect(xhr.url).toMatch(/\/api\/v1\/resumes\/upload\/$/);
    expect(xhr.withCredentials).toBe(true);
    expect(xhr.headers["X-CSRFToken"]).toBe("token-123");
    expect(xhr.body).toBeInstanceOf(FormData);
    expect((xhr.body as FormData).get("file")).toBeInstanceOf(File);

    xhr.upload.onprogress?.({ lengthComputable: true, loaded: 50, total: 100 } as ProgressEvent);
    expect(onProgress).toHaveBeenLastCalledWith(50);

    xhr.status = 202;
    xhr.responseText = JSON.stringify({
      data: { resume: { id: "r1", title: "cv" }, job: { id: "j1", status: "queued" } },
      meta: { request_id: "req-1" },
    });
    xhr.onload?.();

    await expect(pending).resolves.toEqual({
      resume: { id: "r1", title: "cv" },
      job: { id: "j1", status: "queued" },
    });
  });

  it("turns a backend error envelope into an ApiError with the plain message", async () => {
    vi.stubGlobal("XMLHttpRequest", FakeXHR);
    const pending = uploadResume(new File(["x"], "photo.png", { type: "image/png" }));
    const xhr = await waitForRequest();

    xhr.status = 415;
    xhr.responseText = JSON.stringify({
      error: {
        code: "unsupported_format",
        message: "Upload a PDF, DOCX or TXT file.",
        details: null,
        request_id: "req-2",
      },
    });
    xhr.onload?.();

    const error = await pending.catch((caught: unknown) => caught);
    expect(error).toBeInstanceOf(ApiError);
    expect((error as ApiError).code).toBe("unsupported_format");
    expect((error as ApiError).message).toBe("Upload a PDF, DOCX or TXT file.");
  });

  it("reports a network failure with the network_error code", async () => {
    vi.stubGlobal("XMLHttpRequest", FakeXHR);
    const pending = uploadResume(new File(["x"], "cv.txt", { type: "text/plain" }));
    const xhr = await waitForRequest();
    xhr.onerror?.();

    const error = await pending.catch((caught: unknown) => caught);
    expect((error as ApiError).code).toBe("network_error");
  });

  it("rejects with an abort error when the caller cancels", async () => {
    vi.stubGlobal("XMLHttpRequest", FakeXHR);
    const controller = new AbortController();
    const pending = uploadResume(new File(["x"], "cv.txt", { type: "text/plain" }), {
      signal: controller.signal,
    });
    const xhr = await waitForRequest();
    controller.abort();
    expect(xhr).toBeDefined();

    const error = await pending.catch((caught: unknown) => caught);
    expect((error as Error).name).toBe("AbortError");
  });
});

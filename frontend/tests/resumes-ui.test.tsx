import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ConfidenceBadge } from "@/features/resumes/confidence-badge";
import { confidenceLevel, warningLabel } from "@/features/resumes/labels";
import { ResumeList } from "@/features/resumes/resume-list";
import { ResumePreview } from "@/features/resumes/resume-preview";
import { ResumeUploadPanel } from "@/features/resumes/upload-panel";
import type {
  ParsedResume,
  ParseJob,
  ResumePreview as Preview,
  ResumeSummary,
} from "@/types/resumes";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  get: vi.fn(),
  remove: vi.fn(),
  parse: vi.fn(),
  preview: vi.fn(),
  versions: vi.fn(),
  job: vi.fn(),
  uploadResume: vi.fn(),
  push: vi.fn(),
  refresh: vi.fn(),
}));

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: mocks.push, refresh: mocks.refresh, replace: vi.fn() }),
}));

vi.mock("@/services/resumes-api", () => ({
  resumesApi: {
    list: mocks.list,
    get: mocks.get,
    remove: mocks.remove,
    parse: mocks.parse,
    preview: mocks.preview,
    versions: mocks.versions,
    job: mocks.job,
  },
  uploadResume: mocks.uploadResume,
}));

const RESUME_ID = "11111111-2222-4333-8444-555555555555";
const JOB_ID = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee";

function job(overrides: Partial<ParseJob> = {}): ParseJob {
  return {
    id: JOB_ID,
    resume: RESUME_ID,
    version: null,
    status: "succeeded",
    progress: 100,
    error_code: "",
    error_message: "",
    created_at: "2026-12-19T10:00:00Z",
    started_at: null,
    finished_at: null,
    ...overrides,
  };
}

function summary(overrides: Partial<ResumeSummary> = {}): ResumeSummary {
  return {
    id: RESUME_ID,
    title: "Sample resume",
    language: "en",
    latest_version: "v1",
    source_file: {
      id: "f1",
      original_name: "synthetic_resume.txt",
      extension: "txt",
      declared_content_type: "text/plain",
      size_bytes: 800,
      sha256: "abc",
      available: true,
      created_at: "2026-12-19T10:00:00Z",
    },
    latest_parse_job: job(),
    created_at: "2026-12-19T10:00:00Z",
    updated_at: "2026-12-19T10:00:00Z",
    ...overrides,
  };
}

function field<T>(value: T | null, confidence = value === null ? 0 : 0.9) {
  return { value, confidence, evidence: [] };
}

const PARSED: ParsedResume = {
  contact: {
    name: field("Sample Candidate"),
    email: field("sample.candidate@example.test", 0.95),
    phone: field<string>(null),
    location: field<string>(null),
    github_url: field<string>(null),
    linkedin_url: field<string>(null),
    portfolio_url: field<string>(null),
  },
  professional_summary: field<string>(null),
  career_objective: field<string>(null),
  technical_skills: field(["Python", "Django"]),
  soft_skills: field<string[]>(null),
  experience: field<ParsedResume["experience"]["value"] & object>(null),
  education: field<ParsedResume["education"]["value"] & object>(null),
  projects: field<ParsedResume["projects"]["value"] & object>(null),
  certifications: field<string[]>(null),
  achievements: field<string[]>(null),
  languages: field<string[]>(null),
  sections_detected: ["skills"],
  warnings: ["missing_section:experience", "phone_not_found"],
  parser: { format: "txt", page_count: null, ocr_used: false, nlp_model: null },
  overall_confidence: 0.42,
};

const PREVIEW: Preview = {
  resume: RESUME_ID,
  version: "v1",
  version_number: 1,
  overall_confidence: 0.42,
  parsed: PARSED,
  pages: [
    {
      number: null,
      width: null,
      height: null,
      blocks: [{ text: "Sample Candidate", bbox: null, column: null }],
    },
  ],
};

beforeEach(() => {
  vi.clearAllMocks();
  mocks.versions.mockResolvedValue([]);
});

describe("confidence labels", () => {
  it("maps scores to levels at the documented thresholds", () => {
    expect(confidenceLevel(0.8)).toBe("high");
    expect(confidenceLevel(0.79)).toBe("medium");
    expect(confidenceLevel(0.5)).toBe("medium");
    expect(confidenceLevel(0.49)).toBe("low");
    expect(confidenceLevel(0)).toBe("none");
  });

  it("shows the level and percentage, and says Not found for zero", () => {
    const { rerender } = render(<ConfidenceBadge confidence={0.92} />);
    expect(screen.getByText("High confidence (92%)")).toBeInTheDocument();
    rerender(<ConfidenceBadge confidence={0} />);
    expect(screen.getByText("Not found")).toBeInTheDocument();
  });

  it("gives plain text for known warnings and a readable fallback for unknown ones", () => {
    expect(warningLabel("phone_not_found")).toBe("No phone number was found.");
    expect(warningLabel("some_new_warning")).toBe("some new warning");
  });
});

describe("ResumePreview", () => {
  it("shows extracted values, marks missing ones as not found and lists warnings", async () => {
    mocks.get.mockResolvedValue(summary());
    mocks.preview.mockResolvedValue(PREVIEW);
    render(<ResumePreview resumeId={RESUME_ID} />);

    expect(await screen.findByText("sample.candidate@example.test")).toBeInTheDocument();
    expect(screen.getAllByText("Sample Candidate").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Not found in this document").length).toBeGreaterThan(0);
    expect(screen.getByText("No work experience section was found.")).toBeInTheDocument();
    expect(screen.getByText("No phone number was found.")).toBeInTheDocument();
    expect(screen.getByText("Python")).toBeInTheDocument();
  });

  it("does not show invented sections when the document has none", async () => {
    mocks.get.mockResolvedValue(summary());
    mocks.preview.mockResolvedValue(PREVIEW);
    render(<ResumePreview resumeId={RESUME_ID} />);

    await screen.findByText("sample.candidate@example.test");
    expect(screen.queryByRole("region", { name: "Work experience" })).not.toBeInTheDocument();
    expect(screen.queryByRole("region", { name: "Education" })).not.toBeInTheDocument();
  });

  it("explains a failed parse and offers to parse again", async () => {
    mocks.get.mockResolvedValue(
      summary({
        latest_parse_job: job({
          status: "failed",
          error_code: "password_protected",
          error_message: "This file is password protected.",
        }),
      }),
    );
    render(<ResumePreview resumeId={RESUME_ID} />);

    expect(await screen.findByRole("alert")).toHaveTextContent("This file is password protected.");
    expect(screen.getByRole("button", { name: "Parse again" })).toBeInTheDocument();
    expect(mocks.preview).not.toHaveBeenCalled();
  });
});

describe("ResumeList", () => {
  it("asks for confirmation before deleting a resume", async () => {
    mocks.list.mockResolvedValue([summary()]);
    mocks.remove.mockResolvedValue(null);
    render(<ResumeList />);

    fireEvent.click(await screen.findByRole("button", { name: "Delete" }));
    expect(mocks.remove).not.toHaveBeenCalled();

    fireEvent.click(screen.getByRole("button", { name: "Confirm delete" }));
    await waitFor(() => expect(mocks.remove).toHaveBeenCalledWith(RESUME_ID));
  });
});

describe("ResumeUploadPanel", () => {
  it("rejects an unsupported file before any request is made", async () => {
    render(<ResumeUploadPanel />);
    const input = screen.getByLabelText("Resume file");
    fireEvent.change(input, {
      target: { files: [new File(["x"], "photo.png", { type: "image/png" })] },
    });

    expect(await screen.findByRole("alert")).toHaveTextContent("Upload a PDF, DOCX or TXT file.");
    expect(mocks.uploadResume).not.toHaveBeenCalled();
  });

  it("uploads, follows the parse job to success and links to the result", async () => {
    mocks.uploadResume.mockResolvedValue({
      resume: summary(),
      job: job({ status: "queued", progress: 0 }),
    });
    mocks.job.mockResolvedValue(job());
    const onFinished = vi.fn();
    render(<ResumeUploadPanel onFinished={onFinished} />);

    fireEvent.change(screen.getByLabelText("Resume file"), {
      target: { files: [new File(["Sample"], "synthetic_resume.txt", { type: "text/plain" })] },
    });

    const link = await screen.findByRole("link", { name: "Review the parsed result" });
    expect(link).toHaveAttribute("href", `/dashboard/resumes/${RESUME_ID}`);
    await waitFor(() => expect(onFinished).toHaveBeenCalledTimes(1));
  });

  it("shows the server's reason when parsing fails", async () => {
    mocks.uploadResume.mockResolvedValue({
      resume: summary(),
      job: job({ status: "queued", progress: 0 }),
    });
    mocks.job.mockResolvedValue(
      job({
        status: "failed",
        error_code: "scanned_document",
        error_message: "This PDF looks scanned.",
      }),
    );
    render(<ResumeUploadPanel />);

    fireEvent.change(screen.getByLabelText("Resume file"), {
      target: { files: [new File(["%PDF-"], "scan.pdf", { type: "application/pdf" })] },
    });

    expect(await screen.findByRole("alert")).toHaveTextContent("This PDF looks scanned.");
  });
});

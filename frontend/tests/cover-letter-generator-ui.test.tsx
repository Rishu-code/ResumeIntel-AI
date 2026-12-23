import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { CoverLetterWorkspace } from "@/features/cover-letters/cover-letter-workspace";

const mocks = vi.hoisted(() => ({
  list: vi.fn(),
  create: vi.fn(),
  draft: vi.fn(),
  update: vi.fn(),
  download: vi.fn(),
  jobs: vi.fn(),
  resumes: vi.fn(),
}));

vi.mock("@/services/cover-letters-api", () => ({
  coverLettersApi: {
    list: mocks.list,
    create: mocks.create,
    draft: mocks.draft,
    update: mocks.update,
    download: mocks.download,
    remove: vi.fn(),
    get: vi.fn(),
  },
}));
vi.mock("@/services/jobs-api", () => ({ jobsApi: { list: mocks.jobs } }));
vi.mock("@/services/resumes-api", () => ({
  resumesApi: { list: mocks.resumes, versions: vi.fn().mockResolvedValue([]) },
}));

const LETTER = {
  id: "c1",
  title: "Backend role",
  job: null,
  resume_version: "v2",
  body: "",
  company_info: "They build payment tools.",
  tone: "formal",
  variant: 0,
  status: "draft",
  created_at: "",
  updated_at: "",
};

beforeEach(() => {
  mocks.list.mockReset();
  mocks.draft.mockReset();
  mocks.download.mockReset();
  mocks.update.mockReset();
  mocks.jobs.mockResolvedValue([]);
  mocks.resumes.mockResolvedValue([]);
});

describe("cover letter generator", () => {
  it("offers the six tones when creating a letter", async () => {
    mocks.list.mockResolvedValue([]);
    render(<CoverLetterWorkspace />);
    const tone = await screen.findByLabelText("Tone");
    const labels = Array.from(tone.querySelectorAll("option")).map((o) => o.textContent);
    expect(labels).toEqual([
      "Professional",
      "Formal",
      "Concise",
      "Enthusiastic",
      "Fresher",
      "Experienced professional",
    ]);
  });

  it("asks for company details when creating a letter", async () => {
    mocks.list.mockResolvedValue([]);
    render(<CoverLetterWorkspace />);
    expect(
      await screen.findByLabelText("Company details you provide (optional)"),
    ).toBeInTheDocument();
    expect(screen.getByText(/Nothing is looked up online/)).toBeInTheDocument();
  });

  it("disables the downloads until the letter has text", async () => {
    mocks.list.mockResolvedValue([LETTER]);
    render(<CoverLetterWorkspace />);
    expect(await screen.findByRole("button", { name: "Download PDF" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Download DOCX" })).toBeDisabled();
  });

  it("downloads the PDF and DOCX through the export service", async () => {
    mocks.list.mockResolvedValue([{ ...LETTER, body: "Dear team." }]);
    mocks.download.mockResolvedValue(undefined);
    render(<CoverLetterWorkspace />);
    fireEvent.click(await screen.findByRole("button", { name: "Download PDF" }));
    await waitFor(() => expect(mocks.download).toHaveBeenCalledWith("c1", "pdf", "Backend role"));
    fireEvent.click(screen.getByRole("button", { name: "Download DOCX" }));
    await waitFor(() => expect(mocks.download).toHaveBeenCalledWith("c1", "docx", "Backend role"));
  });

  it("shows the export error from the server", async () => {
    mocks.list.mockResolvedValue([{ ...LETTER, body: "Dear team." }]);
    mocks.download.mockRejectedValue(new Error("Draft the letter before exporting it."));
    render(<CoverLetterWorkspace />);
    fireEvent.click(await screen.findByRole("button", { name: "Download PDF" }));
    expect(await screen.findByText("Draft the letter before exporting it.")).toBeInTheDocument();
  });

  it("regenerates the wording, sending the tone and the company details", async () => {
    mocks.list.mockResolvedValue([{ ...LETTER, body: "Dear team." }]);
    mocks.draft.mockResolvedValue({
      body: "New wording.",
      tone: "formal",
      variant: 1,
      claims: ["Python"],
      achievements: ["Cut build time by 50% in 2024"],
      notes: [],
    });
    render(<CoverLetterWorkspace />);
    fireEvent.click(await screen.findByRole("button", { name: "Regenerate wording" }));
    await waitFor(() =>
      expect(mocks.draft).toHaveBeenCalledWith("c1", {
        tone: "formal",
        company_info: "They build payment tools.",
      }),
    );
    expect(await screen.findByText(/Cut build time by 50% in 2024/)).toBeInTheDocument();
  });
});

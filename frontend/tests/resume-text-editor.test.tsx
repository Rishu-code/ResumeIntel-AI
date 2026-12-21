import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { ResumeTextEditor } from "@/features/resumes/resume-text-editor";

const mocks = vi.hoisted(() => ({ versions: vi.fn(), saveEdit: vi.fn() }));

vi.mock("@/services/resume-editor-api", () => ({
  resumeEditorApi: { versions: mocks.versions, saveEdit: mocks.saveEdit },
}));

const LATEST = {
  id: "v2",
  version_number: 2,
  source: "pasted_text",
  content_text: "Experience\n- Built internal dashboards\n",
  created_at: "2026-12-20T10:00:00Z",
};

describe("ResumeTextEditor", () => {
  beforeEach(() => {
    mocks.versions.mockReset();
    mocks.saveEdit.mockReset();
  });

  it("loads the latest version text into the editor", async () => {
    mocks.versions.mockResolvedValue([LATEST]);
    render(<ResumeTextEditor resumeId="r1" />);
    const box = (await screen.findByLabelText("Resume text")) as HTMLTextAreaElement;
    expect(box.value).toBe(LATEST.content_text);
    expect(mocks.versions).toHaveBeenCalledWith("r1");
  });

  it("keeps the save button off until the text changes", async () => {
    mocks.versions.mockResolvedValue([LATEST]);
    render(<ResumeTextEditor resumeId="r1" />);
    await screen.findByLabelText("Resume text");
    expect(screen.getByRole("button", { name: "Save as new version" })).toBeDisabled();
  });

  it("saves the edit as a new version and reports its number", async () => {
    mocks.versions.mockResolvedValue([LATEST]);
    mocks.saveEdit.mockResolvedValue({ ...LATEST, id: "v3", version_number: 3 });
    render(<ResumeTextEditor resumeId="r1" />);
    const box = await screen.findByLabelText("Resume text");
    fireEvent.change(box, { target: { value: "Experience\n- Built reporting APIs\n" } });
    fireEvent.click(screen.getByRole("button", { name: "Save as new version" }));
    expect(await screen.findByText("Saved as version 3.")).toBeInTheDocument();
    expect(mocks.saveEdit).toHaveBeenCalledWith("r1", "Experience\n- Built reporting APIs\n");
  });

  it("does not save a blank text", async () => {
    mocks.versions.mockResolvedValue([LATEST]);
    render(<ResumeTextEditor resumeId="r1" />);
    const box = await screen.findByLabelText("Resume text");
    fireEvent.change(box, { target: { value: "   " } });
    expect(screen.getByRole("button", { name: "Save as new version" })).toBeDisabled();
    expect(mocks.saveEdit).not.toHaveBeenCalled();
  });

  it("shows the server's message when a save fails", async () => {
    mocks.versions.mockResolvedValue([LATEST]);
    mocks.saveEdit.mockRejectedValue(new Error("Resume text is too long."));
    render(<ResumeTextEditor resumeId="r1" />);
    const box = await screen.findByLabelText("Resume text");
    fireEvent.change(box, { target: { value: "changed" } });
    fireEvent.click(screen.getByRole("button", { name: "Save as new version" }));
    await waitFor(() => expect(screen.getByText("Resume text is too long.")).toBeInTheDocument());
  });

  it("explains when a resume has no version yet", async () => {
    mocks.versions.mockResolvedValue([]);
    render(<ResumeTextEditor resumeId="r1" />);
    expect(
      await screen.findByText("This resume has no text version to edit yet."),
    ).toBeInTheDocument();
  });
});

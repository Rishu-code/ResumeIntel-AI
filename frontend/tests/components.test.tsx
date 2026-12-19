import { fireEvent, render, screen, within } from "@testing-library/react";
import { useState } from "react";
import { describe, expect, it, vi } from "vitest";

import { ScoreIndicator, scoreBand } from "@/components/feedback/score-indicator";
import { Breadcrumbs } from "@/components/ui/breadcrumbs";
import { EmptyState } from "@/components/ui/feedback-primitives";
import { Modal } from "@/components/ui/modal";
import { Tabs } from "@/components/ui/tabs";
import {
  ResumeUpload,
  RESUME_MAX_BYTES,
  validateResumeFile,
} from "@/components/upload/resume-upload";
import { useToastStore } from "@/stores/toast-store";

describe("validateResumeFile", () => {
  it("accepts a PDF and a DOCX under the size limit", () => {
    expect(validateResumeFile({ name: "cv.pdf", size: 1000, type: "application/pdf" })).toBeNull();
    expect(
      validateResumeFile({
        name: "cv.docx",
        size: 1000,
        type: "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
      }),
    ).toBeNull();
  });

  it("rejects unsupported types", () => {
    expect(validateResumeFile({ name: "photo.png", size: 1000, type: "image/png" })).toBe("type");
  });

  it("rejects empty files", () => {
    expect(validateResumeFile({ name: "cv.pdf", size: 0, type: "application/pdf" })).toBe("empty");
  });

  it("rejects files over the 5 MB limit", () => {
    expect(
      validateResumeFile({ name: "cv.pdf", size: RESUME_MAX_BYTES + 1, type: "application/pdf" }),
    ).toBe("size");
  });
});

describe("Modal", () => {
  it("renders an accessible dialog when open and nothing when closed", () => {
    const { rerender } = render(
      <Modal open={false} onClose={() => {}} title="Confirm">
        <p>Body</p>
      </Modal>,
    );
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();

    rerender(
      <Modal open onClose={() => {}} title="Confirm">
        <p>Body</p>
      </Modal>,
    );
    expect(screen.getByRole("dialog", { name: "Confirm" })).toBeInTheDocument();
  });

  it("closes on Escape", () => {
    const onClose = vi.fn();
    render(
      <Modal open onClose={onClose} title="Confirm">
        <button type="button">Ok</button>
      </Modal>,
    );
    fireEvent.keyDown(document, { key: "Escape" });
    expect(onClose).toHaveBeenCalledTimes(1);
  });
});

describe("Tabs", () => {
  const items = [
    { id: "one", label: "One", content: <p>First panel</p> },
    { id: "two", label: "Two", content: <p>Second panel</p> },
  ];

  it("shows the first panel and moves selection with the arrow keys", () => {
    render(<Tabs label="Demo tabs" items={items} />);
    const first = screen.getByRole("tab", { name: "One" });
    const second = screen.getByRole("tab", { name: "Two" });

    expect(first).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tabpanel")).toHaveTextContent("First panel");

    fireEvent.keyDown(first, { key: "ArrowRight" });
    expect(second).toHaveAttribute("aria-selected", "true");
    expect(screen.getByRole("tabpanel")).toHaveTextContent("Second panel");
  });
});

describe("ScoreIndicator", () => {
  it("maps scores to bands", () => {
    expect(scoreBand(85)).toBe("strong");
    expect(scoreBand(65)).toBe("good");
    expect(scoreBand(45)).toBe("fair");
    expect(scoreBand(10)).toBe("weak");
  });

  it("exposes the score and band as an accessible label", () => {
    render(<ScoreIndicator score={72} label="Resume score" />);
    expect(screen.getByRole("img", { name: /Resume score: 72 out of 100/ })).toBeInTheDocument();
  });
});

describe("toast store", () => {
  it("adds and dismisses toasts", () => {
    const id = useToastStore.getState().show("Saved", "success");
    expect(
      useToastStore.getState().toasts.some((toast) => toast.id === id && toast.message === "Saved"),
    ).toBe(true);
    useToastStore.getState().dismiss(id);
    expect(useToastStore.getState().toasts.some((toast) => toast.id === id)).toBe(false);
  });
});

describe("Breadcrumbs", () => {
  it("marks the last crumb as the current page", () => {
    render(
      <Breadcrumbs
        items={[
          { label: "Home", href: "/" },
          { label: "Pricing", href: "/pricing" },
          { label: "Compare" },
        ]}
      />,
    );
    const nav = screen.getByRole("navigation", { name: "Breadcrumb" });
    expect(within(nav).getByText("Compare")).toHaveAttribute("aria-current", "page");
    expect(within(nav).getByRole("link", { name: "Home" })).toHaveAttribute("href", "/");
  });
});

describe("EmptyState", () => {
  it("renders a title and description", () => {
    render(<EmptyState title="No resumes yet" description="Upload one to start." />);
    expect(screen.getByRole("heading", { name: "No resumes yet" })).toBeInTheDocument();
    expect(screen.getByText("Upload one to start.")).toBeInTheDocument();
  });
});

describe("ResumeUpload", () => {
  function Harness() {
    const [accepted, setAccepted] = useState<string | null>(null);
    return (
      <>
        <ResumeUpload onFileAccepted={(file) => setAccepted(file.name)} />
        <p data-testid="accepted">{accepted ?? "none"}</p>
      </>
    );
  }

  it("shows an alert and does not accept an unsupported file", () => {
    render(<Harness />);
    const input = screen.getByLabelText("Resume file") as HTMLInputElement;
    const bad = new File(["x"], "photo.png", { type: "image/png" });
    fireEvent.change(input, { target: { files: [bad] } });

    expect(screen.getByRole("alert")).toHaveTextContent(/pdf|docx/i);
    expect(screen.getByTestId("accepted")).toHaveTextContent("none");
  });

  it("accepts a valid PDF", () => {
    render(<Harness />);
    const input = screen.getByLabelText("Resume file") as HTMLInputElement;
    const good = new File(["%PDF-1.4"], "cv.pdf", { type: "application/pdf" });
    fireEvent.change(input, { target: { files: [good] } });

    expect(screen.queryByRole("alert")).not.toBeInTheDocument();
    expect(screen.getByTestId("accepted")).toHaveTextContent("cv.pdf");
  });
});

import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { PortfolioAnalyzer } from "@/features/portfolio/portfolio-analyzer";
import { ApiError } from "@/types/api";

const mocks = vi.hoisted(() => ({ list: vi.fn(), create: vi.fn() }));

vi.mock("@/services/portfolio-api", () => ({
  portfolioApi: { list: mocks.list, create: mocks.create },
}));

const COMPLETED = {
  id: "p1",
  url: "https://ada.example/",
  final_url: "https://ada.example/",
  status: "completed",
  failure_reason: "",
  created_at: "2026-12-23T10:00:00Z",
  findings: [
    {
      id: "title",
      category: "metadata",
      status: "pass",
      title: "Page title",
      detail: "32 characters.",
    },
    {
      id: "contact",
      category: "contact",
      status: "fail",
      title: "Contact information",
      detail: "No contact route found.",
    },
    {
      id: "image_alt",
      category: "accessibility",
      status: "fail",
      title: "Image alt text",
      detail: "2 of 3 images have no alt attribute.",
    },
  ],
  report: {
    limits: "Only public http and https pages are read.",
    summary: { pass: 1, warn: 0, fail: 2, info: 0 },
    recommendations: [
      { check: "contact", priority: "high", action: "Add a visible contact route." },
    ],
    contact_channels: [],
    broken_links: ["https://ada.example/gone"],
    project_sections: 0,
    redirects: [],
    robots: "no_rules",
  },
};

const REFUSED = {
  ...COMPLETED,
  id: "p2",
  url: "https://intranet.example/",
  status: "failed",
  failure_reason: "unsafe_address",
  findings: [],
  report: { limits: "Only public pages." },
};

beforeEach(() => {
  mocks.list.mockReset();
  mocks.create.mockReset();
});

describe("PortfolioAnalyzer", () => {
  it("shows the summary, the recommendations and the checks by category, with no score", async () => {
    mocks.list.mockResolvedValue([COMPLETED]);
    render(<PortfolioAnalyzer />);
    expect(await screen.findByText("1 passed")).toBeInTheDocument();
    expect(screen.getByText("2 to fix")).toBeInTheDocument();
    expect(screen.getByText("Add a visible contact route.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Metadata" })).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Accessibility (static checks)" }),
    ).toBeInTheDocument();
    expect(screen.getByText("https://ada.example/gone")).toBeInTheDocument();
    expect(screen.getByText(/not a score/i)).toBeInTheDocument();
    expect(screen.queryByText(/out of 100/i)).not.toBeInTheDocument();
  });

  it("explains a refused private address in plain words and never shows a result", async () => {
    mocks.list.mockResolvedValue([REFUSED]);
    render(<PortfolioAnalyzer />);
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("private or local network");
    expect(screen.queryByText("What to do next")).not.toBeInTheDocument();
  });

  it("disables the check button until an address is typed", async () => {
    mocks.list.mockResolvedValue([]);
    render(<PortfolioAnalyzer />);
    const button = await screen.findByRole("button", { name: "Check portfolio" });
    expect(button).toBeDisabled();
    fireEvent.change(screen.getByLabelText("Portfolio address"), {
      target: { value: "https://ada.example/" },
    });
    expect(button).toBeEnabled();
  });

  it("shows a loading note while the check runs, then the new result", async () => {
    mocks.list.mockResolvedValue([]);
    let finish: (value: typeof COMPLETED) => void = () => undefined;
    mocks.create.mockReturnValue(new Promise((resolve) => (finish = resolve)));
    render(<PortfolioAnalyzer />);
    fireEvent.change(await screen.findByLabelText("Portfolio address"), {
      target: { value: "https://ada.example/" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check portfolio" }));
    expect(await screen.findByText(/Checking the page/)).toBeInTheDocument();
    finish(COMPLETED);
    expect(await screen.findByText("1 passed")).toBeInTheDocument();
    expect(mocks.create).toHaveBeenCalledWith("https://ada.example/");
  });

  it("shows the server's message when the check cannot be started", async () => {
    mocks.list.mockResolvedValue([]);
    mocks.create.mockRejectedValue(
      new ApiError(400, {
        code: "validation_error",
        message: "Only the standard web ports (80 and 443) are checked.",
        details: null,
        request_id: null,
      }),
    );
    render(<PortfolioAnalyzer />);
    fireEvent.change(await screen.findByLabelText("Portfolio address"), {
      target: { value: "https://ada.example:8443/" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Check portfolio" }));
    expect(
      await screen.findByText("Only the standard web ports (80 and 443) are checked."),
    ).toBeInTheDocument();
  });

  it("shows an empty state when there are no checks", async () => {
    mocks.list.mockResolvedValue([]);
    render(<PortfolioAnalyzer />);
    expect(await screen.findByText("No checks yet")).toBeInTheDocument();
  });

  it("shows the load error", async () => {
    mocks.list.mockRejectedValue(new Error("Offline"));
    render(<PortfolioAnalyzer />);
    await waitFor(() => expect(screen.getByText("Offline")).toBeInTheDocument());
  });
});

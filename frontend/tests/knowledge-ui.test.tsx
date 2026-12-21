import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { KnowledgeWorkspace } from "@/features/knowledge/knowledge-workspace";
import { dashboardNav } from "@/features/dashboard/dashboard-nav";

const mocks = vi.hoisted(() => ({ sources: vi.fn(), search: vi.fn() }));

vi.mock("@/services/knowledge-api", () => ({
  knowledgeApi: { sources: mocks.sources, search: mocks.search },
}));

const SOURCE = {
  slug: "measuring-results",
  title: "Measuring a result",
  publisher: "Example Press",
  url: "",
  licence: "CC-BY-4.0",
  approved_at: "2026-12-20T10:00:00Z",
};

describe("KnowledgeWorkspace", () => {
  beforeEach(() => {
    mocks.sources.mockReset();
    mocks.search.mockReset();
  });

  it("lists approved sources with their licence", async () => {
    mocks.sources.mockResolvedValue([SOURCE]);
    render(<KnowledgeWorkspace />);
    expect(await screen.findByText("Measuring a result")).toBeInTheDocument();
    expect(screen.getByText(/Licence: CC-BY-4.0/)).toBeInTheDocument();
  });

  it("shows an empty state when nothing is approved", async () => {
    mocks.sources.mockResolvedValue([]);
    render(<KnowledgeWorkspace />);
    expect(await screen.findByText("No approved sources yet")).toBeInTheDocument();
  });

  it("shows each hit with its source ID and licence", async () => {
    mocks.sources.mockResolvedValue([SOURCE]);
    mocks.search.mockResolvedValue([
      {
        source_id: "measuring-results",
        chunk_id: "c1",
        text: "A measurable result names a count.",
        licence: "CC-BY-4.0",
        url: "",
        matched_terms: ["measurable"],
      },
    ]);
    render(<KnowledgeWorkspace />);
    await screen.findByText("Measuring a result");
    fireEvent.change(screen.getByLabelText("Search for"), { target: { value: "measurable" } });
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("A measurable result names a count.")).toBeInTheDocument();
    expect(mocks.search).toHaveBeenCalledWith("measurable");
    expect(screen.getAllByText("measuring-results").length).toBeGreaterThan(0);
    expect(document.body.textContent).toContain("Source: measuring-results");
  });

  it("does not search an empty query", async () => {
    mocks.sources.mockResolvedValue([SOURCE]);
    render(<KnowledgeWorkspace />);
    await screen.findByText("Measuring a result");
    fireEvent.click(screen.getByRole("button", { name: "Search" }));
    expect(await screen.findByText("Type a word or phrase to search for.")).toBeInTheDocument();
    expect(mocks.search).not.toHaveBeenCalled();
  });

  it("reports a failed load with the error's message", async () => {
    mocks.sources.mockRejectedValue(new Error("network down"));
    render(<KnowledgeWorkspace />);
    await waitFor(() => expect(screen.getByText("network down")).toBeInTheDocument());
  });

  it("has a Knowledge base entry in the dashboard nav", () => {
    expect(dashboardNav.some((item) => item.href === "/dashboard/knowledge")).toBe(true);
  });
});

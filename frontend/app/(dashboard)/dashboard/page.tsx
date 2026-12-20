import type { Metadata } from "next";

import { SystemStatusCard } from "@/features/system-status/system-status-card";
import { DashboardOverviewView } from "@/features/dashboard/overview";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Dashboard",
  description: "Your ResumeIntel AI dashboard.",
  path: "/dashboard",
  noIndex: true,
});

/** Overview of the signed-in user's resumes and analyses. All figures come from the API. */
export default function DashboardPage() {
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-bold tracking-tight">Overview</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Figures are computed from your own resumes and analyses.
        </p>
      </header>
      <DashboardOverviewView />
      <SystemStatusCard />
    </div>
  );
}

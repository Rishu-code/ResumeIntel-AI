import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { JobsWorkspace } from "@/features/jobs/jobs-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Job matches",
  robots: { index: false, follow: false },
};

export default async function JobsPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/jobs");
  }
  return (
    <div className="mx-auto flex max-w-7xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Job matches</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Compare a job description with a resume version. Scores are textual match estimates from
          fixed rules, not hiring probabilities.
        </p>
      </header>
      <JobsWorkspace />
    </div>
  );
}

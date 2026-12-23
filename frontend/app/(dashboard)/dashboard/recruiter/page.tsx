import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { RecruiterSimulationPanel } from "@/features/recruiter/recruiter-simulation-panel";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Recruiter simulation",
  robots: { index: false, follow: false },
};

export default async function RecruiterPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/recruiter");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Recruiter simulation</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          See how five simulated recruiters might read your resume. This is an AI simulation for
          practice, not a hiring decision.
        </p>
      </header>
      <RecruiterSimulationPanel />
    </div>
  );
}

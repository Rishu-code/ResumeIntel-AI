import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { InterviewWorkspace } from "@/features/interviews/interview-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Mock interviews",
  robots: { index: false, follow: false },
};

export default async function InterviewsPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/interviews");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Mock interviews</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Practise with questions built from your role and resume. Feedback uses a fixed rubric and
          is a practice estimate.
        </p>
      </header>
      <InterviewWorkspace />
    </div>
  );
}

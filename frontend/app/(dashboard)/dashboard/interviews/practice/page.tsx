import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { PracticeWorkspace } from "@/features/interviews/practice/practice-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Interview practice",
  robots: { index: false, follow: false },
};

export default async function InterviewPracticePage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/interviews/practice");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Interview practice</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Practise typed or spoken answers. Voice is optional. Feedback is an AI practice estimate,
          not a judgement of you.
        </p>
      </header>
      <PracticeWorkspace />
    </div>
  );
}

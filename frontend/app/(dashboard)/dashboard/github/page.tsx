import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { GitHubAnalyzer } from "@/features/github/github-analyzer";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "GitHub profile",
  robots: { index: false, follow: false },
};

export default async function GitHubPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/github");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">GitHub profile</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Reads public repositories for READMEs, structure, tests and deployment files, and compares
          them with your resume. Not a measure of ability.
        </p>
      </header>
      <GitHubAnalyzer />
    </div>
  );
}

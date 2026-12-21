import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { CareerWorkspace } from "@/features/career/career-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Career",
  robots: { index: false, follow: false },
};

export default async function CareerPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/career");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Career</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Your profile, roadmaps toward target roles, and improvement goals for your resume.
          Milestones and progress are tracked here, and every score is a fixed-rule estimate.
        </p>
      </header>
      <CareerWorkspace />
    </div>
  );
}

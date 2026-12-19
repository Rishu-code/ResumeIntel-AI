import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { ResumesWorkspace } from "@/features/resumes/resumes-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Resumes",
  robots: { index: false, follow: false },
};

export default async function ResumesPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/resumes");
  }
  return <ResumesWorkspace />;
}

import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { CoverLetterWorkspace } from "@/features/cover-letters/cover-letter-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Cover letters",
  robots: { index: false, follow: false },
};

export default async function CoverLettersPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/cover-letters");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Cover letters</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Drafts are built only from skills and bullets in your resume. Check every line before you
          send a letter.
        </p>
      </header>
      <CoverLetterWorkspace />
    </div>
  );
}

import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { KnowledgeWorkspace } from "@/features/knowledge/knowledge-workspace";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Knowledge base",
  robots: { index: false, follow: false },
};

export default async function KnowledgePage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/knowledge");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Knowledge base</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Approved reference material, with its source and licence shown for every result.
        </p>
      </header>
      <KnowledgeWorkspace />
    </div>
  );
}

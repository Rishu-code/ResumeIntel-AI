import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { PortfolioAnalyzer } from "@/features/portfolio/portfolio-analyzer";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Portfolio check",
  robots: { index: false, follow: false },
};

export default async function PortfolioPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/portfolio");
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <h1 className="text-2xl font-semibold">Portfolio check</h1>
        <p className="text-muted-foreground mt-1 text-sm">
          Checks on the structure, project pages, contact details, accessibility, mobile layout,
          metadata and links of a public portfolio. There is no score.
        </p>
      </header>
      <PortfolioAnalyzer />
    </div>
  );
}

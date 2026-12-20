import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { MatchDetail } from "@/features/jobs/match-detail";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Job match",
  robots: { index: false, follow: false },
};

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

type Params = Promise<{ id: string }>;

export default async function JobMatchPage({ params }: { params: Params }) {
  const { id } = await params;
  const account = await getServerAccount();
  if (!account) {
    redirect(`/login?next=/dashboard/jobs/matches/${encodeURIComponent(id)}`);
  }
  if (!UUID.test(id)) {
    notFound();
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <MatchDetail matchId={id} />
    </div>
  );
}

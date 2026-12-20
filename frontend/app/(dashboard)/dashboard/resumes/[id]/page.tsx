import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { AnalysisPanel } from "@/features/analysis/analysis-panel";
import { ResumeHeatmap } from "@/features/analysis/resume-heatmap";
import { VersionCompare } from "@/features/analysis/version-compare";
import { ResumePreview } from "@/features/resumes/resume-preview";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Resume",
  robots: { index: false, follow: false },
};

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

type Params = Promise<{ id: string }>;

export default async function ResumeDetailPage({ params }: { params: Params }) {
  const { id } = await params;
  const account = await getServerAccount();
  if (!account) {
    redirect(`/login?next=/dashboard/resumes/${encodeURIComponent(id)}`);
  }
  if (!UUID.test(id)) {
    notFound();
  }
  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-10">
      <ResumePreview resumeId={id} />
      <AnalysisPanel resumeId={id} />
      <ResumeHeatmap resumeId={id} />
      <VersionCompare resumeId={id} />
    </div>
  );
}

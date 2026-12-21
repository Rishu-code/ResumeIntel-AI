import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";

import { AnalysisPanel } from "@/features/analysis/analysis-panel";
import { ResumeHeatmap } from "@/features/analysis/resume-heatmap";
import { VersionCompare } from "@/features/analysis/version-compare";
import { EvidencePanel } from "@/features/intelligence/evidence-panel";
import { PipelinePanel } from "@/features/intelligence/pipeline-panel";
import { TwinPanel } from "@/features/intelligence/twin-panel";
import { OptimizerPanel } from "@/features/optimizer/optimizer-panel";
import { ScoreTrendPanel } from "@/features/analysis/score-trend-panel";
import { ResumePreview } from "@/features/resumes/resume-preview";
import { ResumeTextEditor } from "@/features/resumes/resume-text-editor";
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
      <ScoreTrendPanel resumeId={id} />
      <ResumeTextEditor resumeId={id} />
      <TwinPanel resumeId={id} />
      <EvidencePanel resumeId={id} />
      <PipelinePanel resumeId={id} />
      <OptimizerPanel resumeId={id} />
      <ResumeHeatmap resumeId={id} />
      <VersionCompare resumeId={id} />
    </div>
  );
}

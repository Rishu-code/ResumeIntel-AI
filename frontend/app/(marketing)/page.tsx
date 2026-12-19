import type { Metadata } from "next";

import {
  AtsDemoSection,
  BeforeAfterSection,
  CareerSection,
  FaqSection,
  FeaturesSection,
  FinalCta,
  FreeToolsSection,
  HeatmapSection,
  Hero,
  HowItWorksSection,
  PricingPreview,
  RolesSection,
  SampleAnalysisSection,
  UploadSection,
  faqItems,
} from "@/components/marketing/home-sections";
import { PageContainer } from "@/components/layout/page-shell";
import { buildMetadata, faqJsonLd } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Resume Analyzer, ATS Checker and Job Matching",
  description:
    "Analyze your resume, see how it reads to applicant tracking systems, and match it to the roles you want. Explainable checks, with demo data clearly labelled.",
  path: "/",
});

export default function HomePage() {
  const jsonLd = JSON.stringify(faqJsonLd(faqItems)).replace(/</g, "\\u003c");
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: jsonLd }} />
      <PageContainer className="px-0 py-0 sm:px-0 sm:py-0">
        <Hero />
        <div className="mx-auto max-w-7xl space-y-4 px-4 sm:px-6">
          <UploadSection />
          <SampleAnalysisSection />
          <FeaturesSection />
          <HowItWorksSection />
          <AtsDemoSection />
          <HeatmapSection />
          <BeforeAfterSection />
          <CareerSection />
          <RolesSection />
          <FreeToolsSection />
          <PricingPreview />
          <FaqSection />
          <FinalCta />
        </div>
      </PageContainer>
    </>
  );
}

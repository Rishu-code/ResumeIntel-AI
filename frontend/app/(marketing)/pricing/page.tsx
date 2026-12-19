import type { Metadata } from "next";

import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { PricingPreview } from "@/components/marketing/home-sections";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Pricing",
  description:
    "ResumeIntel AI pricing. Prices are not set yet; plan contents are planned and will be announced before any charge.",
  path: "/pricing",
});

export default function PricingPage() {
  return (
    <PageContainer>
      <PageHeader
        crumbs={[{ label: "Home", href: "/" }, { label: "Pricing" }]}
        title="Pricing"
        lead="Prices are not set yet. We will announce final prices, and what the free tier includes, before anyone is charged."
      />
      <div className="-mt-6">
        <PricingPreview />
      </div>
    </PageContainer>
  );
}

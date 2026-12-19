import type { Metadata } from "next";

import { VerifyEmailPanel } from "@/components/forms/verify-email-panel";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Verify email",
  description: "Confirm your ResumeIntel AI email address.",
  path: "/verify-email",
  noIndex: true,
});

type SearchParams = Promise<{ token?: string | string[] }>;

export default async function VerifyEmailPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  const token = (Array.isArray(params.token) ? params.token[0] : params.token) ?? "";
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader title="Verify your email" lead="Confirming the link from your inbox." />
        <div className="mt-8">
          <VerifyEmailPanel token={token} />
        </div>
      </div>
    </PageContainer>
  );
}

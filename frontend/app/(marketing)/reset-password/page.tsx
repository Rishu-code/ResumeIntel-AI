import type { Metadata } from "next";

import { ResetPasswordForm } from "@/components/forms/auth-forms";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Reset password",
  description: "Choose a new ResumeIntel AI password.",
  path: "/reset-password",
  noIndex: true,
});

type SearchParams = Promise<{ uid?: string | string[]; token?: string | string[] }>;

function first(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value) ?? "";
}

export default async function ResetPasswordPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader title="Reset password" lead="Choose a new password for your account." />
        <div className="mt-8">
          <ResetPasswordForm uid={first(params.uid)} token={first(params.token)} />
        </div>
      </div>
    </PageContainer>
  );
}

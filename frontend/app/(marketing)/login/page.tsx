import type { Metadata } from "next";

import { LoginForm } from "@/components/forms/auth-forms";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Log in",
  description: "Log in to your ResumeIntel AI account.",
  path: "/login",
  noIndex: true,
});

type SearchParams = Promise<{ next?: string | string[]; error?: string | string[] }>;

function first(value: string | string[] | undefined): string | undefined {
  return Array.isArray(value) ? value[0] : value;
}

export default async function LoginPage({ searchParams }: { searchParams: SearchParams }) {
  const params = await searchParams;
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader title="Log in" lead="Use the email and password you registered with." />
        <div className="mt-8">
          <LoginForm nextPath={first(params.next)} initialError={first(params.error)} />
        </div>
      </div>
    </PageContainer>
  );
}

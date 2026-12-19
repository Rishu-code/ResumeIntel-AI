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

export default function LoginPage() {
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader
          title="Log in"
          lead="Accounts are not connected yet. This form only checks what you type."
        />
        <div className="mt-8">
          <LoginForm />
        </div>
      </div>
    </PageContainer>
  );
}

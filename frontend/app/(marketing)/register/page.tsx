import type { Metadata } from "next";

import { RegisterForm } from "@/components/forms/auth-forms";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Create account",
  description: "Create a ResumeIntel AI account.",
  path: "/register",
  noIndex: true,
});

export default function RegisterPage() {
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader
          title="Create account"
          lead="We will email you a link to verify your address before you can log in."
        />
        <div className="mt-8">
          <RegisterForm />
        </div>
      </div>
    </PageContainer>
  );
}

import type { Metadata } from "next";

import { ForgotPasswordForm } from "@/components/forms/auth-forms";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Forgot password",
  description: "Request a link to reset your ResumeIntel AI password.",
  path: "/forgot-password",
  noIndex: true,
});

export default function ForgotPasswordPage() {
  return (
    <PageContainer>
      <div className="mx-auto max-w-md">
        <PageHeader
          title="Forgot password"
          lead="Enter your email and we will send a reset link if an account exists."
        />
        <div className="mt-8">
          <ForgotPasswordForm />
        </div>
      </div>
    </PageContainer>
  );
}

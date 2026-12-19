import type { Metadata } from "next";

import { ContactForm } from "@/components/forms/contact-form";
import { PageContainer, PageHeader } from "@/components/layout/page-shell";
import { buildMetadata } from "@/lib/seo";

export const metadata: Metadata = buildMetadata({
  title: "Contact",
  description:
    "Contact ResumeIntel AI about questions, problems, privacy requests or partnerships.",
  path: "/contact",
});

export default function ContactPage() {
  return (
    <PageContainer>
      <PageHeader
        crumbs={[{ label: "Home", href: "/" }, { label: "Contact" }]}
        title="Contact"
        lead="Questions, problems, privacy requests and partnership enquiries. Sending is not connected yet, so this form does not deliver messages today."
      />
      <div className="mt-10 max-w-2xl">
        <ContactForm />
      </div>
    </PageContainer>
  );
}

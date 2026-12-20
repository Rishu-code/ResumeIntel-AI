import Link from "next/link";

import { PageHeader, Section } from "@/components/layout/page-shell";
import { jsonLdScript } from "@/services/seo-api";
import type { RolePage } from "@/types/seo";

/** Renders one role checker page: H1, intro, FAQ and the server-built JSON-LD (FR-701). */
export function RolePageView({ page }: { page: RolePage }) {
  const crumbs = [
    { label: "Home", href: "/" },
    { label: "Resume checkers", href: "/resume-analyzer" },
    { label: page.role_name },
  ];
  return (
    <>
      {page.structured_data.map((block, index) => (
        <script
          // Built by the server from stored text; escaped by jsonLdScript.
          key={`jsonld-${index}`}
          type="application/ld+json"
          dangerouslySetInnerHTML={{ __html: jsonLdScript(block) }}
        />
      ))}
      <PageHeader crumbs={crumbs} title={page.h1} lead={page.intro} />
      <div className="mt-10 grid max-w-3xl gap-8">
        <Section heading="Check your resume" className="py-0">
          <p className="text-muted-foreground">
            Run the first check without signing up. The result is an estimate from fixed checks, not
            an ATS system&apos;s result.{" "}
            <Link className="underline" href="/resume-analyzer">
              Open the resume analyzer
            </Link>
            .
          </p>
        </Section>
        <Section heading="Frequently asked questions" className="py-0">
          <dl className="flex flex-col gap-6">
            {page.faq.map((item) => (
              <div key={item.question}>
                <dt className="font-medium">{item.question}</dt>
                <dd className="text-muted-foreground mt-2">{item.answer}</dd>
              </div>
            ))}
          </dl>
        </Section>
      </div>
    </>
  );
}

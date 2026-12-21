import { PageHeader, Section } from "@/components/layout/page-shell";
import { FirstScoreForm } from "@/components/marketing/first-score-form";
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
          <p className="text-muted-foreground mb-6">
            Paste your resume for a first estimate. No account is needed. The result is an estimate
            from fixed checks, not an ATS system&apos;s result.
          </p>
          <FirstScoreForm />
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

import { BookOpen, FileText, LayoutTemplate } from "lucide-react";
import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { ToolUploadPreview } from "@/components/marketing/tool-upload-preview";
import { PageContainer, PageHeader, Section } from "@/components/layout/page-shell";
import { Badge, EmptyState } from "@/components/ui/feedback-primitives";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { getPage, pages, type PageDefinition } from "@/content/pages";
import { buildMetadata } from "@/lib/seo";

interface Params {
  slug: string;
}

export function generateStaticParams(): Params[] {
  return pages.map((page) => ({ slug: page.slug }));
}

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { slug } = await params;
  const page = getPage(slug);
  if (!page) return {};
  return buildMetadata({ title: page.title, description: page.description, path: `/${page.slug}` });
}

function StatusBanner({ page }: { page: PageDefinition }) {
  const isDraft = page.kind === "legal";
  return (
    <div
      role="note"
      className="border-border bg-card flex flex-col gap-2 rounded-xl border p-4 text-sm sm:flex-row sm:items-center sm:gap-3"
    >
      <Badge tone={page.status === "live" ? "success" : "warning"}>
        {isDraft ? "Draft" : page.status === "live" ? "Live" : "Planned"}
      </Badge>
      <p className="text-muted-foreground">{page.statusNote}</p>
    </div>
  );
}

export default async function ContentPage({ params }: { params: Promise<Params> }) {
  const { slug } = await params;
  const page = getPage(slug);
  if (!page) notFound();

  const crumbs = [{ label: "Home", href: "/" }, { label: page.title }];
  const isEmptyKind = page.kind === "examples" || page.kind === "templates" || page.kind === "blog";

  return (
    <PageContainer>
      <PageHeader crumbs={crumbs} title={page.h1} lead={page.lead} />
      <div className="mt-8">
        <StatusBanner page={page} />
      </div>

      {isEmptyKind ? (
        <Section className="pt-10">
          <EmptyState
            icon={
              page.kind === "blog" ? (
                <BookOpen />
              ) : page.kind === "templates" ? (
                <LayoutTemplate />
              ) : (
                <FileText />
              )
            }
            title={
              page.kind === "blog"
                ? "No articles yet"
                : page.kind === "templates"
                  ? "No templates yet"
                  : "No examples yet"
            }
            description="We will publish these once they are written and reviewed. Nothing is shown here until then."
            action={{ label: "Explore the planned features", href: "/features" }}
          />
        </Section>
      ) : null}

      {page.kind === "tool" ? (
        <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_1.1fr]">
          <h2 className="sr-only">About this tool</h2>
          <div className="flex flex-col gap-6">
            {page.sections.map((section) => (
              <Card key={section.heading}>
                <CardHeader>
                  <CardTitle>{section.heading}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-muted-foreground">{section.body}</p>
                  {section.bullets ? (
                    <ul className="text-muted-foreground mt-3 list-disc space-y-1 pl-5 text-sm">
                      {section.bullets.map((bullet) => (
                        <li key={bullet}>{bullet}</li>
                      ))}
                    </ul>
                  ) : null}
                </CardContent>
              </Card>
            ))}
          </div>
          <ToolUploadPreview toolName={page.title} />
        </div>
      ) : null}

      {!isEmptyKind && page.kind !== "tool" && page.sections.length > 0 ? (
        <div className="mt-10 grid max-w-3xl gap-6">
          {page.sections.map((section) => (
            <Section
              key={section.heading}
              id={section.heading.toLowerCase().replace(/[^a-z0-9]+/g, "-")}
              heading={section.heading}
              className="py-0"
            >
              <p className="text-muted-foreground">{section.body}</p>
              {section.bullets ? (
                <ul className="text-muted-foreground mt-3 list-disc space-y-1 pl-5">
                  {section.bullets.map((bullet) => (
                    <li key={bullet}>{bullet}</li>
                  ))}
                </ul>
              ) : null}
            </Section>
          ))}
        </div>
      ) : null}
    </PageContainer>
  );
}

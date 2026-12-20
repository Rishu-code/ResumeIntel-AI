import type { Metadata } from "next";
import { notFound } from "next/navigation";

import { PageContainer } from "@/components/layout/page-shell";
import { RolePageView } from "@/components/marketing/role-page-view";
import { buildMetadata } from "@/lib/seo";
import { getRolePage } from "@/services/seo-api";

interface Params {
  slug: string;
}

export async function generateMetadata({ params }: { params: Promise<Params> }): Promise<Metadata> {
  const { slug } = await params;
  const page = await getRolePage(slug);
  if (!page) return {};
  return buildMetadata({
    title: page.title,
    description: page.meta_description,
    path: page.path,
  });
}

export default async function RoleCheckerPage({ params }: { params: Promise<Params> }) {
  const { slug } = await params;
  const page = await getRolePage(slug);
  if (!page) notFound();
  return (
    <PageContainer>
      <RolePageView page={page} />
    </PageContainer>
  );
}

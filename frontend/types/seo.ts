/** A published role checker page, as served by GET /api/v1/seo/role-pages/{slug}/ (FR-701). */
export interface RolePageFaq {
  question: string;
  answer: string;
}

export interface RolePage {
  id: string;
  slug: string;
  path: string;
  role_name: string;
  title: string;
  h1: string;
  meta_description: string;
  intro: string;
  faq: RolePageFaq[];
  structured_data: Record<string, unknown>[];
  published_at: string | null;
}

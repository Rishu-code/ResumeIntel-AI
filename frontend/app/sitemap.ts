import type { MetadataRoute } from "next";

import { pages } from "@/content/pages";
import { site } from "@/lib/site";

/** Public, indexable routes only. Auth pages and the dashboard are excluded. */
const staticRoutes = ["/", "/pricing", "/contact"] as const;

export default function sitemap(): MetadataRoute.Sitemap {
  const now = new Date();
  const routes = [
    ...staticRoutes.map((path) => ({ path, priority: path === "/" ? 1 : 0.8 })),
    ...pages.map((page) => ({ path: `/${page.slug}`, priority: 0.7 })),
  ];
  return routes.map(({ path, priority }) => ({
    url: `${site.url}${path === "/" ? "" : path}`,
    lastModified: now,
    changeFrequency: "monthly" as const,
    priority,
  }));
}

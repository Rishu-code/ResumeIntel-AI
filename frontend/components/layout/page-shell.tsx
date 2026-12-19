import type { ReactNode } from "react";

import { Breadcrumbs, type Crumb } from "@/components/ui/breadcrumbs";
import { cn } from "@/lib/utils";

/** Standard content wrapper: breadcrumbs, a single h1, optional lead text and actions. */
export function PageHeader({
  crumbs,
  title,
  lead,
  actions,
  className,
}: {
  crumbs?: Crumb[];
  title: string;
  lead?: string;
  actions?: ReactNode;
  className?: string;
}) {
  return (
    <header className={cn("flex flex-col gap-4", className)}>
      {crumbs ? <Breadcrumbs items={crumbs} /> : null}
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div className="max-w-3xl">
          <h1 className="text-3xl font-bold tracking-tight text-balance sm:text-4xl">{title}</h1>
          {lead ? <p className="text-muted-foreground mt-3 text-base sm:text-lg">{lead}</p> : null}
        </div>
        {actions ? <div className="flex shrink-0 flex-wrap gap-3">{actions}</div> : null}
      </div>
    </header>
  );
}

/** Wraps public page content. The <main> element carries the skip-link target. */
export function PageContainer({
  children,
  className,
}: {
  children: ReactNode;
  className?: string;
}) {
  return (
    <main
      id="main-content"
      tabIndex={-1}
      className={cn("mx-auto w-full max-w-7xl px-4 py-12 outline-none sm:px-6 sm:py-16", className)}
    >
      {children}
    </main>
  );
}

/** Section with consistent spacing and an optional labelled heading. */
export function Section({
  id,
  heading,
  lead,
  children,
  className,
}: {
  id?: string;
  heading?: string;
  lead?: string;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      id={id}
      aria-labelledby={heading && id ? `${id}-heading` : undefined}
      className={cn("py-14 sm:py-20", className)}
    >
      {heading ? (
        <div className="mb-10 max-w-2xl">
          <h2
            id={id ? `${id}-heading` : undefined}
            className="text-2xl font-bold tracking-tight text-balance sm:text-3xl"
          >
            {heading}
          </h2>
          {lead ? <p className="text-muted-foreground mt-3">{lead}</p> : null}
        </div>
      ) : null}
      {children}
    </section>
  );
}

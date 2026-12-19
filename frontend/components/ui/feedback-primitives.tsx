import Link from "next/link";
import type { ReactNode } from "react";

import { buttonClass } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export function Badge({
  children,
  tone = "neutral",
  className,
}: {
  children: ReactNode;
  tone?: "neutral" | "primary" | "success" | "warning" | "error" | "accent";
  className?: string;
}) {
  const tones: Record<string, string> = {
    neutral: "bg-muted text-foreground",
    primary: "bg-primary/10 text-primary",
    success: "bg-success/10 text-success-text",
    warning: "bg-warning/10 text-warning-text",
    error: "bg-error/10 text-error-text",
    accent: "bg-accent/15 text-foreground",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full px-2.5 py-0.5 text-xs font-semibold",
        tones[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

/** Determinate progress bar with an accessible name. */
export function Progress({
  value,
  label,
  tone = "primary",
  className,
}: {
  value: number;
  label: string;
  tone?: "primary" | "success" | "warning" | "error";
  className?: string;
}) {
  const clamped = Math.min(100, Math.max(0, Math.round(value)));
  const fills: Record<string, string> = {
    primary: "bg-primary",
    success: "bg-success",
    warning: "bg-warning",
    error: "bg-error",
  };
  return (
    <div className={cn("flex flex-col gap-1.5", className)}>
      <div className="text-muted-foreground flex justify-between text-xs">
        <span>{label}</span>
        <span>{clamped}%</span>
      </div>
      <div
        role="progressbar"
        aria-label={label}
        aria-valuemin={0}
        aria-valuemax={100}
        aria-valuenow={clamped}
        className="bg-muted h-2 w-full overflow-hidden rounded-full"
      >
        <div
          className={cn("h-full rounded-full transition-[width] duration-500", fills[tone])}
          style={{ width: `${clamped}%` }}
        />
      </div>
    </div>
  );
}

/** Placeholder shown while content loads. Hidden from assistive tech; pair with a status message. */
export function Skeleton({ className }: { className?: string }) {
  return <div aria-hidden="true" className={cn("bg-muted animate-pulse rounded-md", className)} />;
}

export function SkeletonCard() {
  return (
    <div role="status" aria-label="Loading" className="border-border bg-card rounded-xl border p-6">
      <Skeleton className="mb-4 h-5 w-1/3" />
      <Skeleton className="mb-2 h-4 w-full" />
      <Skeleton className="mb-2 h-4 w-5/6" />
      <Skeleton className="h-4 w-2/3" />
      <span className="sr-only">Loading content</span>
    </div>
  );
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon?: ReactNode;
  title: string;
  description: string;
  action?: { label: string; href: string };
}) {
  return (
    <div className="border-border bg-card flex flex-col items-center rounded-xl border border-dashed px-6 py-12 text-center">
      {icon ? <div className="text-muted-foreground mb-4 [&_svg]:size-10">{icon}</div> : null}
      <h2 className="text-lg font-semibold">{title}</h2>
      <p className="text-muted-foreground mt-2 max-w-md text-sm">{description}</p>
      {action ? (
        <Link href={action.href as never} className={cn(buttonClass("outline"), "mt-6")}>
          {action.label}
        </Link>
      ) : null}
    </div>
  );
}

export function ErrorState({
  title = "Something went wrong",
  description,
  onRetry,
}: {
  title?: string;
  description: string;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="border-error/40 bg-error/5 rounded-xl border p-6">
      <h2 className="text-error-text text-lg font-semibold">{title}</h2>
      <p className="text-foreground mt-2 text-sm">{description}</p>
      {onRetry ? (
        <button
          type="button"
          onClick={onRetry}
          className="border-border bg-card hover:bg-muted mt-4 cursor-pointer rounded-lg border px-4 py-2 text-sm font-semibold"
        >
          Try again
        </button>
      ) : null}
    </div>
  );
}

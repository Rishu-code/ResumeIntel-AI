"use client";

import { useId, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";

/**
 * Shows on hover and keyboard focus, hides on blur, mouse leave or Escape.
 * The trigger is linked with aria-describedby so screen readers announce the text.
 * Tooltips are supplementary: never put required information only in a tooltip.
 */
export function Tooltip({
  content,
  children,
  className,
}: {
  content: string;
  children: ReactNode;
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();

  return (
    <span
      className={cn("relative inline-flex", className)}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onKeyDown={(event) => {
        if (event.key === "Escape") setOpen(false);
      }}
      onBlur={() => setOpen(false)}
      onFocus={() => setOpen(true)}
    >
      <span aria-describedby={open ? id : undefined} className="inline-flex">
        {children}
      </span>
      <span
        id={id}
        role="tooltip"
        hidden={!open}
        className="bg-foreground text-background pointer-events-none absolute bottom-full left-1/2 z-40 mb-2 w-max max-w-64 -translate-x-1/2 rounded-md px-2.5 py-1.5 text-xs shadow-md"
      >
        {content}
      </span>
    </span>
  );
}

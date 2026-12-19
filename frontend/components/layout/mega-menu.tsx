"use client";

import { ChevronDown } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";

import { cn } from "@/lib/utils";
import type { NavGroup } from "@/lib/site";

/**
 * Mega menu for the product tools. Opens on click (works on touch and keyboard), closes on
 * Escape, outside click, or when focus leaves the component. Links are plain anchors inside
 * a disclosure, so they work even before JavaScript loads on the server-rendered page.
 */
export function MegaMenu({ label, groups }: { label: string; groups: NavGroup[] }) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const panelId = useId();

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setOpen(false);
        rootRef.current?.querySelector<HTMLButtonElement>("button")?.focus();
      }
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div
      ref={rootRef}
      className="relative"
      onBlur={(event) => {
        if (!rootRef.current?.contains(event.relatedTarget as Node | null)) setOpen(false);
      }}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
        className="text-foreground hover:bg-muted focus-visible:ring-ring inline-flex h-10 cursor-pointer items-center gap-1 rounded-lg px-3 text-sm font-medium focus-visible:ring-2"
      >
        {label}
        <ChevronDown
          className={cn("size-4 transition-transform", open && "rotate-180")}
          aria-hidden="true"
        />
      </button>
      <div
        id={panelId}
        hidden={!open}
        className="border-border bg-card absolute left-0 z-40 mt-2 w-[min(44rem,90vw)] rounded-2xl border p-5 shadow-xl"
      >
        <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
          {groups.map((group) => (
            <div key={group.label}>
              <h2 className="text-muted-foreground mb-2 text-xs font-semibold tracking-wide uppercase">
                {group.label}
              </h2>
              <ul className="flex flex-col gap-1">
                {group.links.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href as never}
                      onClick={() => setOpen(false)}
                      className="hover:bg-muted focus-visible:bg-muted block rounded-lg px-3 py-2 focus-visible:outline-none"
                    >
                      <span className="block text-sm font-medium">{link.label}</span>
                      {link.description ? (
                        <span className="text-muted-foreground block text-xs">
                          {link.description}
                        </span>
                      ) : null}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

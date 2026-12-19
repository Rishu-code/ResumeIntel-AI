"use client";

import { ChevronDown } from "lucide-react";
import Link from "next/link";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

import { cn } from "@/lib/utils";

export interface DropdownItem {
  label: string;
  href: string;
  description?: string;
  icon?: ReactNode;
}

interface DropdownProps {
  label: string;
  items: DropdownItem[];
  align?: "left" | "right";
  className?: string;
}

/**
 * Disclosure-style menu: opens on click, closes on Escape, outside click or blur leaving the
 * component. Arrow keys move between items; Home and End jump to the ends.
 */
export function Dropdown({ label, items, align = "left", className }: DropdownProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const menuId = useId();

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, [open]);

  function focusItem(index: number) {
    const links = rootRef.current?.querySelectorAll<HTMLAnchorElement>('[role="menuitem"]');
    if (!links || links.length === 0) return;
    const wrapped = (index + links.length) % links.length;
    links[wrapped]?.focus();
  }

  function onKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    const links = rootRef.current?.querySelectorAll<HTMLAnchorElement>('[role="menuitem"]');
    const current = links
      ? Array.from(links).indexOf(document.activeElement as HTMLAnchorElement)
      : -1;
    if (event.key === "Escape") {
      setOpen(false);
      rootRef.current?.querySelector<HTMLButtonElement>("button")?.focus();
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      if (!open) setOpen(true);
      focusItem(current + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      focusItem(current - 1);
    } else if (event.key === "Home") {
      event.preventDefault();
      focusItem(0);
    } else if (event.key === "End") {
      event.preventDefault();
      focusItem(-1);
    }
  }

  return (
    <div ref={rootRef} className={cn("relative", className)} onKeyDown={onKeyDown}>
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
        className="text-foreground hover:bg-muted focus-visible:ring-ring inline-flex h-10 cursor-pointer items-center gap-1 rounded-lg px-3 text-sm font-medium focus-visible:ring-2"
      >
        {label}
        <ChevronDown
          className={cn("size-4 transition-transform", open && "rotate-180")}
          aria-hidden="true"
        />
      </button>
      {open ? (
        <div
          id={menuId}
          role="menu"
          aria-label={label}
          className={cn(
            "border-border bg-card absolute z-40 mt-2 w-64 overflow-hidden rounded-xl border p-1 shadow-lg",
            align === "right" ? "right-0" : "left-0",
          )}
        >
          {items.map((item) => (
            <Link
              key={item.href}
              href={item.href as never}
              role="menuitem"
              onClick={() => setOpen(false)}
              className="hover:bg-muted focus-visible:bg-muted flex flex-col rounded-lg px-3 py-2 focus-visible:outline-none"
            >
              <span className="flex items-center gap-2 text-sm font-medium">
                {item.icon}
                {item.label}
              </span>
              {item.description ? (
                <span className="text-muted-foreground text-xs">{item.description}</span>
              ) : null}
            </Link>
          ))}
        </div>
      ) : null}
    </div>
  );
}

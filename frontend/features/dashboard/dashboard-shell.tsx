"use client";

import { Bell, Menu, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useId, useRef, useState, type ReactNode } from "react";

import { Button } from "@/components/ui/button";
import { ThemeToggle } from "@/components/ui/theme-toggle";
import { Badge } from "@/components/ui/feedback-primitives";
import { cn } from "@/lib/utils";
import { site } from "@/lib/site";
import { authApi } from "@/services/auth-api";
import type { Account } from "@/types/auth";

import { dashboardNav } from "./dashboard-nav";

function SidebarLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  return (
    <nav aria-label="Dashboard" className="flex flex-col gap-1">
      {dashboardNav.map((item) => {
        const Icon = item.icon;
        const active = item.href !== undefined && pathname === item.href;
        if (!item.href) {
          return (
            <span
              key={item.label}
              aria-disabled="true"
              className="text-muted-foreground/70 flex cursor-not-allowed items-center gap-3 rounded-lg px-3 py-2 text-sm"
            >
              <Icon className="size-4" aria-hidden="true" />
              <span className="flex-1">{item.label}</span>
              <Badge tone="neutral">Planned</Badge>
            </span>
          );
        }
        return (
          <Link
            key={item.label}
            href={item.href as never}
            aria-current={active ? "page" : undefined}
            onClick={onNavigate}
            className={cn(
              "focus-visible:ring-ring flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium focus-visible:ring-2 focus-visible:outline-none",
              active ? "bg-primary/10 text-primary" : "text-foreground hover:bg-muted",
            )}
          >
            <Icon className="size-4" aria-hidden="true" />
            {item.label}
          </Link>
        );
      })}
    </nav>
  );
}

function NotificationsButton() {
  const [open, setOpen] = useState(false);
  const panelId = useId();
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    return () => document.removeEventListener("mousedown", onPointer);
  }, [open]);

  return (
    <div ref={rootRef} className="relative">
      <Button
        variant="ghost"
        size="icon"
        aria-label="Notifications (demo)"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((value) => !value)}
      >
        <Bell aria-hidden="true" />
      </Button>
      <div
        id={panelId}
        hidden={!open}
        role="region"
        aria-label="Notifications"
        className="border-border bg-card absolute right-0 z-40 mt-2 w-80 max-w-[90vw] rounded-xl border p-4 shadow-lg"
      >
        <p className="text-warning-text mb-3 text-xs font-semibold">Synthetic demo notifications</p>
        <ul className="space-y-3 text-sm">
          <li>Demo: your sample resume was checked. (No real account data.)</li>
          <li>Demo: a job description match is ready to review.</li>
        </ul>
      </div>
    </div>
  );
}

function initialsFor(account: Account): string {
  const source = account.display_name || account.email;
  const parts = source.split(/[\s@._-]+/).filter(Boolean);
  return (parts[0]?.[0] ?? "?").concat(parts[1]?.[0] ?? "").toUpperCase();
}

function ProfileMenu({ account }: { account: Account }) {
  const [open, setOpen] = useState(false);
  const [signingOut, setSigningOut] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);
  const menuId = useId();
  const router = useRouter();

  async function signOut() {
    setSigningOut(true);
    try {
      await authApi.logout();
    } finally {
      // Leave the dashboard even if the request failed: the session cookie is then unusable anyway.
      router.replace("/login");
      router.refresh();
    }
  }

  useEffect(() => {
    if (!open) return;
    function onPointer(event: MouseEvent) {
      if (!rootRef.current?.contains(event.target as Node)) setOpen(false);
    }
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onPointer);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onPointer);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative">
      <button
        type="button"
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls={menuId}
        onClick={() => setOpen((value) => !value)}
        className="hover:bg-muted focus-visible:ring-ring flex cursor-pointer items-center gap-2 rounded-full p-1 pr-3 focus-visible:ring-2 focus-visible:outline-none"
      >
        <span
          aria-hidden="true"
          className="from-primary to-secondary flex size-8 items-center justify-center rounded-full bg-gradient-to-br text-xs font-bold text-white"
        >
          {initialsFor(account)}
        </span>
        <span className="hidden text-sm font-medium sm:inline">
          {account.display_name || account.email}
        </span>
      </button>
      <div
        id={menuId}
        role="menu"
        hidden={!open}
        aria-label="Profile"
        className="border-border bg-card absolute right-0 z-40 mt-2 w-56 rounded-xl border p-1 shadow-lg"
      >
        <p className="text-muted-foreground truncate px-3 py-2 text-xs" title={account.email}>
          {account.email}
        </p>
        <Link
          href="/dashboard/account"
          role="menuitem"
          onClick={() => setOpen(false)}
          className="text-foreground hover:bg-muted block rounded-lg px-3 py-2 text-sm"
        >
          Account settings
        </Link>
        <button
          type="button"
          role="menuitem"
          onClick={signOut}
          disabled={signingOut}
          className="text-foreground hover:bg-muted block w-full rounded-lg px-3 py-2 text-left text-sm disabled:opacity-60"
        >
          {signingOut ? "Signing out…" : "Sign out"}
        </button>
      </div>
    </div>
  );
}

/** Responsive dashboard frame: fixed sidebar on large screens, a dialog-style drawer below. */
export function DashboardShell({ children, account }: { children: ReactNode; account: Account }) {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const drawerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!drawerOpen) return;
    const opener = document.activeElement as HTMLElement | null;
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    const focusable = () =>
      Array.from(
        drawerRef.current?.querySelectorAll<HTMLElement>("a[href],button:not([disabled])") ?? [],
      );
    focusable()[0]?.focus();
    function onKey(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setDrawerOpen(false);
        return;
      }
      if (event.key !== "Tab") return;
      const items = focusable();
      if (items.length === 0) return;
      const first = items[0]!;
      const last = items[items.length - 1]!;
      if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    document.addEventListener("keydown", onKey);
    return () => {
      document.body.style.overflow = previous;
      document.removeEventListener("keydown", onKey);
      opener?.focus();
    };
  }, [drawerOpen]);

  return (
    <div className="flex min-h-screen">
      <aside
        aria-label="Sidebar"
        className="border-border bg-card sticky top-0 hidden h-screen w-64 shrink-0 flex-col gap-6 border-r p-4 lg:flex"
      >
        <Link href="/" className="px-3 font-bold">
          {site.name}
        </Link>
        <SidebarLinks />
      </aside>

      {drawerOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div
            className="absolute inset-0 bg-[var(--overlay)]"
            aria-hidden="true"
            onClick={() => setDrawerOpen(false)}
          />
          <div
            ref={drawerRef}
            role="dialog"
            aria-modal="true"
            aria-label="Dashboard navigation"
            className="bg-card relative flex h-full w-72 max-w-[85vw] flex-col gap-6 p-4 shadow-xl"
          >
            <div className="flex items-center justify-between">
              <span className="px-3 font-bold">{site.name}</span>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Close navigation"
                onClick={() => setDrawerOpen(false)}
              >
                <X aria-hidden="true" />
              </Button>
            </div>
            <SidebarLinks onNavigate={() => setDrawerOpen(false)} />
          </div>
        </div>
      ) : null}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="border-border bg-background/90 sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b px-4 backdrop-blur sm:px-6">
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="icon"
              className="lg:hidden"
              aria-label="Open navigation"
              aria-expanded={drawerOpen}
              onClick={() => setDrawerOpen(true)}
            >
              <Menu aria-hidden="true" />
            </Button>
            <Badge tone="warning">Preview: synthetic data</Badge>
          </div>
          <div className="flex items-center gap-1">
            <ThemeToggle />
            <NotificationsButton />
            <ProfileMenu account={account} />
          </div>
        </header>
        <main id="main-content" tabIndex={-1} className="flex-1 p-4 outline-none sm:p-6 lg:p-8">
          {children}
        </main>
      </div>
    </div>
  );
}

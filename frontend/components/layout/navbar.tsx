"use client";

import { Menu, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { MegaMenu } from "@/components/layout/mega-menu";
import { Button, buttonClass } from "@/components/ui/button";
import { ThemeToggle } from "@/components/ui/theme-toggle";
import { cn } from "@/lib/utils";
import { primaryNav, site, toolGroups } from "@/lib/site";

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="border-border bg-background/90 sticky top-0 z-30 border-b backdrop-blur">
      <nav
        aria-label="Main"
        className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-4 sm:px-6"
      >
        <div className="flex items-center gap-2">
          <Link href="/" className="flex items-center gap-2 font-bold tracking-tight">
            <span
              aria-hidden="true"
              className="from-primary to-secondary flex size-8 items-center justify-center rounded-lg bg-gradient-to-br text-sm font-bold text-white"
            >
              RI
            </span>
            <span>{site.name}</span>
          </Link>
        </div>

        <div className="hidden items-center gap-1 lg:flex">
          <MegaMenu label="Product" groups={toolGroups} />
          {primaryNav.map((item) => (
            <Link
              key={item.href}
              href={item.href as never}
              className="text-foreground hover:bg-muted focus-visible:ring-ring rounded-lg px-3 py-2 text-sm font-medium focus-visible:ring-2"
            >
              {item.label}
            </Link>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <ThemeToggle />
          <Link href="/login" className={cn(buttonClass("ghost", "sm"), "hidden sm:inline-flex")}>
            Log in
          </Link>
          <Link
            href="/register"
            className={cn(buttonClass("primary", "sm"), "hidden sm:inline-flex")}
          >
            Get started
          </Link>
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            aria-expanded={mobileOpen}
            aria-controls="mobile-nav"
            aria-label={mobileOpen ? "Close menu" : "Open menu"}
            onClick={() => setMobileOpen((value) => !value)}
          >
            {mobileOpen ? <X aria-hidden="true" /> : <Menu aria-hidden="true" />}
          </Button>
        </div>
      </nav>

      <div
        id="mobile-nav"
        hidden={!mobileOpen}
        className="border-border bg-card border-t lg:hidden"
      >
        <div className="mx-auto flex max-w-7xl flex-col gap-6 px-4 py-6 sm:px-6">
          {toolGroups.map((group) => (
            <div key={group.label}>
              <h2 className="text-muted-foreground mb-2 text-xs font-semibold tracking-wide uppercase">
                {group.label}
              </h2>
              <ul className="flex flex-col">
                {group.links.map((link) => (
                  <li key={link.href}>
                    <Link
                      href={link.href as never}
                      onClick={() => setMobileOpen(false)}
                      className="hover:bg-muted block rounded-lg px-3 py-2 text-sm"
                    >
                      {link.label}
                    </Link>
                  </li>
                ))}
              </ul>
            </div>
          ))}
          <ul className="border-border flex flex-col border-t pt-4">
            {primaryNav.map((item) => (
              <li key={item.href}>
                <Link
                  href={item.href as never}
                  onClick={() => setMobileOpen(false)}
                  className="hover:bg-muted block rounded-lg px-3 py-2 text-sm font-medium"
                >
                  {item.label}
                </Link>
              </li>
            ))}
          </ul>
          <div className="grid grid-cols-2 gap-3">
            <Link href="/login" className={buttonClass("outline")}>
              Log in
            </Link>
            <Link href="/register" className={buttonClass("primary")}>
              Get started
            </Link>
          </div>
        </div>
      </div>
    </header>
  );
}

import Link from "next/link";

import { footerNav, site } from "@/lib/site";

export function Footer() {
  return (
    <footer className="border-border bg-card mt-24 border-t">
      <div className="mx-auto grid max-w-7xl gap-10 px-4 py-14 sm:px-6 md:grid-cols-[1.4fr_repeat(4,1fr)]">
        <div>
          <p className="text-lg font-bold">{site.name}</p>
          <p className="text-muted-foreground mt-2 max-w-xs text-sm">{site.tagline}</p>
          <p className="text-muted-foreground mt-4 text-xs">
            Features described on this site are either live or marked as planned. Nothing here is a
            guarantee of interviews or job offers.
          </p>
        </div>
        {footerNav.map((group) => (
          <nav key={group.label} aria-label={group.label}>
            <h2 className="text-sm font-semibold">{group.label}</h2>
            <ul className="mt-3 flex flex-col gap-2">
              {group.links.map((link) => (
                <li key={link.href}>
                  <Link
                    href={link.href as never}
                    className="text-muted-foreground hover:text-foreground text-sm hover:underline"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </nav>
        ))}
      </div>
      <div className="border-border border-t">
        <p className="text-muted-foreground mx-auto max-w-7xl px-4 py-6 text-xs sm:px-6">
          © {new Date().getFullYear()} {site.name}. All rights reserved.
        </p>
      </div>
    </footer>
  );
}

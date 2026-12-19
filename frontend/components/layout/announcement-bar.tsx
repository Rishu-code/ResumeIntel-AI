import Link from "next/link";

/** Top announcement. Text describes the current status honestly; it makes no performance claims. */
export function AnnouncementBar() {
  return (
    <div className="from-primary to-secondary bg-gradient-to-r text-center text-sm text-white">
      <p className="mx-auto flex max-w-7xl flex-wrap items-center justify-center gap-x-2 px-4 py-2">
        <span>Early access: the free resume tools are being built in public.</span>
        <Link
          href="/features#roadmap"
          className="font-semibold underline underline-offset-4 focus-visible:ring-2 focus-visible:ring-white focus-visible:outline-none"
        >
          See what is live and what is planned
        </Link>
      </p>
    </div>
  );
}

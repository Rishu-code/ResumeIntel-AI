import { redirect } from "next/navigation";
import type { ReactNode } from "react";

import { DashboardShell } from "@/features/dashboard/dashboard-shell";
import { getServerAccount } from "@/lib/server-auth";

/**
 * Protected area. The API validates the session on every render (expired or forged cookies fail
 * here, not just in the proxy). Signed-out visitors go to login and come back afterwards.
 */
export default async function DashboardLayout({ children }: { children: ReactNode }) {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard");
  }
  return <DashboardShell account={account}>{children}</DashboardShell>;
}

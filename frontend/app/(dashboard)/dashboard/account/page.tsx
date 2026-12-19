import type { Metadata } from "next";
import { redirect } from "next/navigation";

import { AccountSettings } from "@/features/dashboard/account-settings";
import { getServerAccount } from "@/lib/server-auth";

export const metadata: Metadata = {
  title: "Account settings",
  robots: { index: false, follow: false },
};

export default async function AccountPage() {
  const account = await getServerAccount();
  if (!account) {
    redirect("/login?next=/dashboard/account");
  }
  return <AccountSettings account={account} />;
}

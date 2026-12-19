"use client";

import Link from "next/link";
import { useEffect, useState } from "react";

import { Card, CardContent } from "@/components/ui/card";
import { authErrorMessage } from "@/lib/auth-messages";
import { authApi } from "@/services/auth-api";

type State =
  { status: "checking" } | { status: "verified" } | { status: "failed"; message: string };

/** Confirms the emailed verification token once, when the page opens. */
export function VerifyEmailPanel({ token }: { token: string }) {
  const [state, setState] = useState<State>(
    token ? { status: "checking" } : { status: "failed", message: "This link is incomplete." },
  );

  useEffect(() => {
    if (!token) return;
    let active = true;
    authApi
      .verifyEmail(token)
      .then(() => active && setState({ status: "verified" }))
      .catch((error: unknown) => {
        if (active) setState({ status: "failed", message: authErrorMessage(error) });
      });
    return () => {
      active = false;
    };
  }, [token]);

  return (
    <Card>
      <CardContent className="grid gap-4 pt-6" aria-live="polite">
        {state.status === "checking" ? <p className="text-sm">Checking your link…</p> : null}
        {state.status === "verified" ? (
          <p className="text-sm">Your email is verified. You can log in now.</p>
        ) : null}
        {state.status === "failed" ? (
          <p role="alert" className="text-error-text text-sm">
            {state.message}
          </p>
        ) : null}
        <Link
          href="/login"
          className="text-primary text-sm font-semibold underline underline-offset-4"
        >
          Go to log in
        </Link>
      </CardContent>
    </Card>
  );
}

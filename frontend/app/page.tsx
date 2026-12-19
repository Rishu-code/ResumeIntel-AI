import { SystemStatusCard } from "@/features/system-status/system-status-card";
import { env } from "@/lib/env";

export default function HomePage() {
  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 px-6 py-16">
      <header className="space-y-2">
        <p className="text-muted-foreground text-sm">{env.NEXT_PUBLIC_APP_NAME}</p>
        <h1 className="text-3xl font-semibold tracking-tight">
          Analyze. Optimize. Upskill. Get Hired.
        </h1>
        <p className="text-muted-foreground">
          Foundation build. Resume features arrive in later phases; this page confirms the frontend
          can reach the backend.
        </p>
      </header>
      <SystemStatusCard />
    </main>
  );
}

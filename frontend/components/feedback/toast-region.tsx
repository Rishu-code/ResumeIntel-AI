"use client";

import { CircleAlert, CircleCheck, Info, X } from "lucide-react";
import { useEffect } from "react";

import { useToastStore, type Toast } from "@/stores/toast-store";
import { cn } from "@/lib/utils";

const AUTO_DISMISS_MS = 5000;

const icons = {
  success: CircleCheck,
  error: CircleAlert,
  info: Info,
} as const;

const iconTone = {
  success: "text-success-text",
  error: "text-error-text",
  info: "text-primary",
} as const;

function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: (id: string) => void }) {
  const Icon = icons[toast.tone];

  useEffect(() => {
    const timer = window.setTimeout(() => onDismiss(toast.id), AUTO_DISMISS_MS);
    return () => window.clearTimeout(timer);
  }, [toast.id, onDismiss]);

  return (
    <div className="border-border bg-card pointer-events-auto flex w-full items-start gap-3 rounded-xl border p-4 shadow-lg">
      <Icon className={cn("mt-0.5 size-5 shrink-0", iconTone[toast.tone])} aria-hidden="true" />
      <p className="text-foreground flex-1 text-sm">{toast.message}</p>
      <button
        type="button"
        onClick={() => onDismiss(toast.id)}
        aria-label="Dismiss notification"
        className="text-muted-foreground hover:bg-muted hover:text-foreground cursor-pointer rounded-md p-1"
      >
        <X className="size-4" aria-hidden="true" />
      </button>
    </div>
  );
}

/**
 * Renders the toast queue in a polite live region, so screen readers announce new messages
 * without moving focus.
 */
export function ToastRegion() {
  const toasts = useToastStore((state) => state.toasts);
  const dismiss = useToastStore((state) => state.dismiss);

  return (
    <div
      aria-live="polite"
      aria-atomic="false"
      className="pointer-events-none fixed inset-x-0 bottom-0 z-[60] flex flex-col items-center gap-2 p-4 sm:items-end sm:p-6"
    >
      {toasts.map((toast) => (
        <div key={toast.id} className="w-full max-w-sm">
          <ToastItem toast={toast} onDismiss={dismiss} />
        </div>
      ))}
    </div>
  );
}

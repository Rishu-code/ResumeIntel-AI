import { create } from "zustand";

export type ToastTone = "success" | "error" | "info";

export interface Toast {
  id: string;
  tone: ToastTone;
  message: string;
}

interface ToastState {
  toasts: Toast[];
  show: (message: string, tone?: ToastTone) => string;
  dismiss: (id: string) => void;
}

let counter = 0;

/** Client-only notification queue. Toasts auto-dismiss in the region component. */
export const useToastStore = create<ToastState>()((set) => ({
  toasts: [],
  show: (message, tone = "info") => {
    counter += 1;
    const id = `toast-${counter}`;
    set((state) => ({ toasts: [...state.toasts.slice(-4), { id, tone, message }] }));
    return id;
  },
  dismiss: (id) => set((state) => ({ toasts: state.toasts.filter((toast) => toast.id !== id) })),
}));

export function showToast(message: string, tone?: ToastTone): string {
  return useToastStore.getState().show(message, tone);
}

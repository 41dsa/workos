"use client";

import { useEffect } from "react";

export type ToastTone = "success" | "error" | "info";

export type ToastState = {
  tone: ToastTone;
  message: string;
} | null;

type ToastProps = {
  toast: ToastState;
  onClose: () => void;
  durationMs?: number;
};

const TONE_CLASS: Record<ToastTone, string> = {
  success: "border-success bg-white text-success",
  error: "border-danger bg-white text-danger",
  info: "border-line bg-white text-ink",
};

export function Toast({ toast, onClose, durationMs = 3200 }: ToastProps) {
  useEffect(() => {
    if (!toast) return;
    const timer = window.setTimeout(onClose, durationMs);
    return () => window.clearTimeout(timer);
  }, [toast, onClose, durationMs]);

  if (!toast) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="pointer-events-none fixed right-6 top-6 z-50 max-w-sm"
    >
      <div
        className={`pointer-events-auto border px-4 py-3 text-sm shadow-sm ${TONE_CLASS[toast.tone]}`}
      >
        {toast.message}
      </div>
    </div>
  );
}

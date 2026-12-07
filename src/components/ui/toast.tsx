"use client";

import { Toaster as SonnerToaster, toast } from "sonner";

/**
 * DESIGN_SPEC 3.9 toasts on top of sonner. Use `toast.success / toast.error / toast.info / toast(...)` from here or "sonner".
 * Bottom-right desktop, bottom-center mobile; 360 wide; white, border, radius lg, shadow-lg, 3px semantic left bar.
 * Success/info auto-dismiss after 5s; errors persist until dismissed.
 */
export function Toaster() {
  return (
    <SonnerToaster
      position="bottom-right"
      visibleToasts={3}
      duration={5000}
      closeButton
      gap={8}
      toastOptions={{
        unstyled: true,
        classNames: {
          toast:
            "vb-toast group flex w-full items-start gap-2.5 rounded-lg border border-border border-l-[3px] border-l-border-strong bg-surface px-4 py-3 text-ink shadow-lg sm:w-[360px] [&_svg]:size-4",
          title: "text-sm font-medium text-ink",
          description: "mt-0.5 text-sm text-muted",
          actionButton: "ml-auto h-7 shrink-0 rounded-md px-2 text-sm font-medium text-primary hover:bg-hover",
          cancelButton: "h-7 shrink-0 rounded-md px-2 text-sm text-ink-2 hover:bg-hover",
          closeButton:
            "!left-auto !right-1 !top-1 !translate-x-0 !translate-y-0 !border-0 !bg-transparent text-muted hover:!bg-hover",
          success: "!border-l-success [&_[data-icon]]:text-success",
          error: "!border-l-danger [&_[data-icon]]:text-danger",
          warning: "!border-l-warning-fill [&_[data-icon]]:text-warning-fill",
          info: "!border-l-info [&_[data-icon]]:text-info",
          icon: "mt-0.5 shrink-0",
        },
      }}
    />
  );
}

/** Error toasts persist (spec 3.9). */
export function toastError(message: string, description?: string) {
  return toast.error(message, { description, duration: Infinity });
}

export { toast };

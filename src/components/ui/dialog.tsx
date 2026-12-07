"use client";

import { useEffect, useId, useRef } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

export type DialogSize = "confirm" | "form" | "preview";
const WIDTH: Record<DialogSize, string> = { confirm: "sm:max-w-[480px]", form: "sm:max-w-[640px]", preview: "sm:max-w-[880px]" };

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: React.ReactNode;
  children: React.ReactNode;
  footer?: React.ReactNode;
  className?: string;
  /** DESIGN_SPEC 3.8 widths: confirm 480 (default), form 640, preview 880. */
  size?: DialogSize;
  /** CSS selector of the element to focus on open (e.g. "[data-autofocus]"). Defaults to the first field, else the first button. */
  initialFocus?: string;
}

/**
 * DESIGN_SPEC 3.8. Native <dialog> (focus trap, Escape, focus return handled by the browser).
 * Mobile renders as a bottom sheet; >=640 as a centred panel.
 */
export function Dialog({ open, onClose, title, description, children, footer, className, size = "confirm", initialFocus }: DialogProps) {
  const ref = useRef<HTMLDialogElement>(null);
  const titleId = useId();
  const descId = useId();
  useEffect(() => {
    const d = ref.current;
    if (!d) return;
    if (open && !d.open) {
      if (typeof d.showModal === "function") d.showModal();
      else d.setAttribute("open", "");
      const target =
        (initialFocus && d.querySelector<HTMLElement>(initialFocus)) ||
        d.querySelector<HTMLElement>("[data-autofocus], input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled])");
      target?.focus();
    } else if (!open && d.open) {
      if (typeof d.close === "function") d.close();
      else d.removeAttribute("open");
    }
  }, [open, initialFocus]);
  return (
    <dialog
      ref={ref}
      aria-labelledby={titleId}
      aria-describedby={description ? descId : undefined}
      aria-modal="true"
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
      className={cn(
        "vb-dialog flex-col overflow-hidden border border-border bg-surface p-0 text-ink shadow-lg open:flex",
        "mx-0 mt-auto mb-0 max-h-[85vh] w-full max-w-full rounded-t-xl",
        "sm:m-auto sm:w-[calc(100%-2rem)] sm:rounded-xl",
        WIDTH[size],
        className,
      )}
    >
      {open && (
        <>
          <div className="flex items-start justify-between gap-4 px-6 pt-5 pb-3">
            <div className="min-w-0">
              <h2 id={titleId} className="text-md font-semibold text-ink">{title}</h2>
              {description && <p id={descId} className="mt-1 text-sm text-muted">{description}</p>}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close dialog"
              className="-mr-2 -mt-1 inline-flex size-8 shrink-0 items-center justify-center rounded-md text-muted transition-colors duration-(--duration-fast) hover:bg-hover hover:text-ink"
            >
              <X className="size-4" strokeWidth={1.75} aria-hidden />
            </button>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-6 pb-5 pt-1">{children}</div>
          {footer && (
            <div className="flex flex-col-reverse gap-2 border-t border-border px-6 py-4 sm:flex-row sm:justify-end">{footer}</div>
          )}
        </>
      )}
    </dialog>
  );
}

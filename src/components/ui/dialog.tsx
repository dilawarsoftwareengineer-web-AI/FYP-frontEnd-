"use client";

import { useEffect, useId, useRef } from "react";
import { X } from "lucide-react";
import { Dialog as AstryxDialog } from "@astryxdesign/core/Dialog";
import { cn } from "@/lib/utils";

export type DialogSize = "confirm" | "form" | "preview";
const WIDTH: Record<DialogSize, number> = { confirm: 480, form: 640, preview: 880 };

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

/** Astryx Dialog (focus trap, Escape, focus return) with a titled header, scrolling body and footer. */
export function Dialog({ open, onClose, title, description, children, footer, className, size = "confirm", initialFocus }: DialogProps) {
  const body = useRef<HTMLDivElement>(null);
  const titleId = useId();
  const descId = useId();
  useEffect(() => {
    if (!open) return;
    // After the dialog has opened and placed its own focus.
    const frame = requestAnimationFrame(() => {
      const d = body.current;
      const target =
        (initialFocus && d?.querySelector<HTMLElement>(initialFocus)) ||
        d?.querySelector<HTMLElement>("[data-autofocus], input:not([type=hidden]):not([disabled]), select:not([disabled]), textarea:not([disabled])");
      target?.focus();
    });
    return () => cancelAnimationFrame(frame);
  }, [open, initialFocus]);
  return (
    <AstryxDialog
      isOpen={open}
      onOpenChange={(next) => !next && onClose()}
      width={WIDTH[size]}
      padding={0}
      maxHeight="85dvh"
      aria-labelledby={titleId}
      aria-describedby={description ? descId : undefined}
      className={cn("text-ink", className)}
    >
      {open && (
        <div ref={body} className="flex max-h-[85dvh] min-h-0 flex-col">
          <div className="flex items-start justify-between gap-4 px-6 pt-5 pb-3">
            <div className="min-w-0">
              <h2 id={titleId} className="text-md font-semibold text-ink">{title}</h2>
              {description && <p id={descId} className="mt-1 text-sm text-muted">{description}</p>}
            </div>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close dialog"
              className="-mr-2 -mt-1 inline-flex size-8 shrink-0 items-center justify-center rounded-md text-muted hover:bg-hover hover:text-ink max-md:size-11"
            >
              <X className="size-4" strokeWidth={1.75} aria-hidden />
            </button>
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto px-6 pb-5 pt-1">{children}</div>
          {footer && <div className="flex flex-col-reverse gap-2 border-t border-border px-6 py-4 sm:flex-row sm:justify-end">{footer}</div>}
        </div>
      )}
    </AstryxDialog>
  );
}

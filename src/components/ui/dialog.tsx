"use client";

import { forwardRef, ReactNode } from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

interface DialogProps {
  open: boolean;
  onClose: () => void;
  title?: string;
  children: ReactNode;
  className?: string;
}

const Dialog = forwardRef<HTMLDivElement, DialogProps>(
  ({ open, onClose, title, children, className }, ref) => {
    if (!open) return null;

    return (
      <div className="fixed inset-0 z-50 flex items-center justify-center">
        <div
          className="absolute inset-0 bg-black/50"
          onClick={onClose}
        />
        <div
          ref={ref}
          className={cn(
            "relative bg-surface rounded-lg shadow-lg max-w-lg w-full mx-4 max-h-[90vh] overflow-auto",
            className
          )}
        >
          {title && (
            <div className="flex items-center justify-between p-6 border-b border-border">
              <h2 className="text-lg font-semibold text-primary-text">{title}</h2>
              <button
                onClick={onClose}
                className="p-1 rounded hover:bg-primary-background transition-colors"
              >
                <X className="w-5 h-5 text-secondary-text" />
              </button>
            </div>
          )}
          <div className="p-6">{children}</div>
        </div>
      </div>
    );
  }
);

Dialog.displayName = "Dialog";

export { Dialog };

import { forwardRef, useId, type TextareaHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export interface TextareaProps extends TextareaHTMLAttributes<HTMLTextAreaElement> {
  label?: string;
  error?: string;
}

export const Textarea = forwardRef<HTMLTextAreaElement, TextareaProps>(({ className, label, error, id, ...props }, ref) => {
  const auto = useId();
  const tid = id ?? auto;
  return (
    <div className="w-full">
      {label && <label htmlFor={tid} className="mb-1.5 block text-sm font-medium text-ink">{label}</label>}
      <textarea
        ref={ref}
        id={tid}
        aria-invalid={!!error || undefined}
        aria-describedby={error ? `${tid}-err` : undefined}
        className={cn(
          "min-h-24 w-full rounded-md border border-border bg-surface px-3 py-2 text-sm text-ink placeholder:text-muted focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/40",
          error && "border-danger",
          className,
        )}
        {...props}
      />
      {error && <p id={`${tid}-err`} role="alert" className="mt-1 text-sm text-danger">{error}</p>}
    </div>
  );
});
Textarea.displayName = "Textarea";

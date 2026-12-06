import { forwardRef, useId, type InputHTMLAttributes } from "react";
import { cn } from "@/lib/utils";

export interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
}

export const fieldClasses =
  "w-full h-10 rounded-md border border-border bg-surface px-3 text-sm text-ink placeholder:text-muted focus:outline-none focus:ring-2 focus:ring-primary/40 focus:border-primary disabled:cursor-not-allowed disabled:opacity-60";

export const Input = forwardRef<HTMLInputElement, InputProps>(({ className, label, error, hint, id, ...props }, ref) => {
  const auto = useId();
  const inputId = id ?? auto;
  const describedBy = error ? `${inputId}-err` : hint ? `${inputId}-hint` : undefined;
  return (
    <div className="w-full">
      {label && (
        <div className="mb-1.5 flex items-baseline gap-1">
          <label htmlFor={inputId} className="text-sm font-medium text-ink">
            {label}
          </label>
          {props.required && (
            <span className="text-sm text-danger" aria-hidden>
              *
            </span>
          )}
        </div>
      )}
      <input
        ref={ref}
        id={inputId}
        aria-invalid={!!error || undefined}
        aria-describedby={describedBy}
        className={cn(fieldClasses, error && "border-danger focus:ring-danger/30", className)}
        {...props}
      />
      {hint && !error && <p id={`${inputId}-hint`} className="mt-1 text-xs text-muted">{hint}</p>}
      {error && <p id={`${inputId}-err`} role="alert" className="mt-1 text-sm text-danger">{error}</p>}
    </div>
  );
});
Input.displayName = "Input";

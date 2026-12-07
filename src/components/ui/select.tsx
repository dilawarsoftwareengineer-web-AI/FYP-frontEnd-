import { forwardRef, useId, type SelectHTMLAttributes } from "react";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";
import { FieldError, FieldHint, FieldLabel, fieldClasses } from "./input";

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "children"> {
  label?: string;
  error?: string;
  hint?: string;
  optional?: boolean;
  options: { value: string; label: string }[];
  placeholder?: string;
  wrapperClassName?: string;
}

/** DESIGN_SPEC 3.2. Native select: fully keyboard and screen-reader accessible. */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, error, hint, optional, options, placeholder, className, wrapperClassName, id, ...props }, ref) => {
    const auto = useId();
    const sid = id ?? auto;
    const describedBy = error ? `${sid}-err` : hint ? `${sid}-hint` : undefined;
    return (
      <div className={cn("w-full", wrapperClassName)}>
        {label && <FieldLabel htmlFor={sid} optional={optional}>{label}</FieldLabel>}
        <div className="relative">
          <select
            ref={ref}
            id={sid}
            aria-invalid={!!error || undefined}
            aria-describedby={describedBy}
            className={cn(fieldClasses, "appearance-none pr-8", className)}
            {...props}
          >
            {placeholder !== undefined && <option value="">{placeholder}</option>}
            {options.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 size-4 -translate-y-1/2 text-muted" strokeWidth={1.75} aria-hidden />
        </div>
        {hint && !error && <FieldHint id={`${sid}-hint`}>{hint}</FieldHint>}
        {error && <FieldError id={`${sid}-err`}>{error}</FieldError>}
      </div>
    );
  },
);
Select.displayName = "Select";

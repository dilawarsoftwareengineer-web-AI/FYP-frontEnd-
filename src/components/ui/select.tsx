import { forwardRef, useId, type SelectHTMLAttributes } from "react";
import { cn } from "@/lib/utils";
import { fieldClasses } from "./input";

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, "children"> {
  label?: string;
  error?: string;
  options: { value: string; label: string }[];
  placeholder?: string;
}

/** Native select: fully keyboard and screen-reader accessible. */
export const Select = forwardRef<HTMLSelectElement, SelectProps>(
  ({ label, error, options, placeholder, className, id, ...props }, ref) => {
    const auto = useId();
    const sid = id ?? auto;
    return (
      <div className="w-full">
        {label && <label htmlFor={sid} className="mb-1.5 block text-sm font-medium text-ink">{label}</label>}
        <select
          ref={ref}
          id={sid}
          aria-invalid={!!error || undefined}
          className={cn(fieldClasses, "pr-8", error && "border-danger", className)}
          {...props}
        >
          {placeholder !== undefined && <option value="">{placeholder}</option>}
          {options.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>
        {error && <p role="alert" className="mt-1 text-sm text-danger">{error}</p>}
      </div>
    );
  },
);
Select.displayName = "Select";

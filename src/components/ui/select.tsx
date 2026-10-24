"use client";

import { forwardRef, useState } from "react";
import { cn } from "@/lib/utils";
import { ChevronDown, Check } from "lucide-react";

interface SelectProps {
  label?: string;
  options: { value: string; label: string }[];
  value?: string;
  onChange: (value: string) => void;
  placeholder?: string;
  error?: string;
  className?: string;
}

const Select = forwardRef<HTMLDivElement, SelectProps>(
  ({ label, options, value, onChange, placeholder, error, className }, ref) => {
    const [isOpen, setIsOpen] = useState(false);

    const selectedOption = options.find((opt) => opt.value === value);

    return (
      <div ref={ref} className={cn("w-full relative", className)}>
        {label && (
          <label className="block text-sm font-medium text-primary-text mb-1.5">
            {label}
          </label>
        )}
        <button
          type="button"
          onClick={() => setIsOpen(!isOpen)}
          className={cn(
            "w-full h-10 px-3 rounded-lg border border-border bg-surface text-primary-text flex items-center justify-between focus:outline-none focus:ring-2 focus:ring-primary-emerald focus:border-transparent transition-colors",
            error && "border-error focus:ring-error"
          )}
        >
          <span className={cn(!selectedOption && "text-secondary-text")}>
            {selectedOption?.label || placeholder}
          </span>
          <ChevronDown className="w-4 h-4 text-secondary-text" />
        </button>
        {error && <p className="mt-1 text-sm text-error">{error}</p>}

        {isOpen && (
          <>
            <div
              className="fixed inset-0 z-10"
              onClick={() => setIsOpen(false)}
            />
            <div className="absolute z-20 w-full mt-1 bg-surface border border-border rounded-lg shadow-lg max-h-60 overflow-auto">
              {options.map((option) => (
                <button
                  key={option.value}
                  type="button"
                  onClick={() => {
                    onChange(option.value);
                    setIsOpen(false);
                  }}
                  className={cn(
                    "w-full px-3 py-2 text-left text-sm hover:bg-primary-background transition-colors flex items-center justify-between",
                    option.value === value && "bg-light-emerald"
                  )}
                >
                  {option.label}
                  {option.value === value && (
                    <Check className="w-4 h-4 text-primary-emerald" />
                  )}
                </button>
              ))}
            </div>
          </>
        )}
      </div>
    );
  }
);

Select.displayName = "Select";

export { Select };

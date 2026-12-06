import { forwardRef, type ButtonHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

export type ButtonVariant = "primary" | "secondary" | "ghost" | "danger" | "link";
export type ButtonSize = "sm" | "md" | "lg";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
}

export function buttonClasses(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string) {
  return cn(
    "inline-flex items-center justify-center gap-2 rounded-md font-medium whitespace-nowrap transition-colors focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary disabled:cursor-not-allowed disabled:opacity-50",
    {
      "bg-primary text-white hover:bg-primary-hover": variant === "primary",
      "border border-border bg-surface text-ink hover:bg-page": variant === "secondary",
      "text-ink hover:bg-page": variant === "ghost",
      "border border-danger/40 bg-surface text-danger hover:bg-danger/5": variant === "danger",
      "h-auto px-0 text-primary underline-offset-4 hover:underline": variant === "link",
      "h-8 px-3 text-sm": size === "sm" && variant !== "link",
      "h-10 px-4 text-sm": size === "md" && variant !== "link",
      "h-11 px-5 text-base": size === "lg" && variant !== "link",
    },
    className,
  );
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", loading, disabled, children, type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={buttonClasses(variant, size, className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden />}
      {children}
    </button>
  ),
);
Button.displayName = "Button";

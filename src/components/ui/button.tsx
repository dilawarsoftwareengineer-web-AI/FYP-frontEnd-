import { ButtonHTMLAttributes, forwardRef } from "react";
import { cn } from "@/lib/utils";

interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost" | "danger";
  size?: "sm" | "md" | "lg";
}

const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => {
    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center rounded-lg font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
          {
            "bg-primary-emerald text-white hover:bg-primary-emerald/90 focus-visible:ring-primary-emerald":
              variant === "primary",
            "bg-surface border border-border text-primary-text hover:bg-primary-background focus-visible:ring-primary-navy":
              variant === "secondary",
            "text-primary-text hover:bg-primary-background focus-visible:ring-primary-navy":
              variant === "ghost",
            "bg-error text-white hover:bg-error/90 focus-visible:ring-error":
              variant === "danger",
            "h-8 px-3 text-sm": size === "sm",
            "h-10 px-4 text-base": size === "md",
            "h-12 px-6 text-lg": size === "lg",
          },
          className
        )}
        {...props}
      />
    );
  }
);

Button.displayName = "Button";

export { Button };

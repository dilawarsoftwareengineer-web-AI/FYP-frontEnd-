import { forwardRef, type ButtonHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";
import { cn } from "@/lib/utils";

/**
 * DESIGN_SPEC 3.1. `danger` is kept as a backward-compatible alias of `destructive-secondary`
 * (outlined red), which is what existing pages used it for.
 */
export type ButtonVariant = "primary" | "secondary" | "ghost" | "destructive" | "destructive-secondary" | "danger" | "link";
export type ButtonSize = "sm" | "md" | "lg" | "icon" | "icon-sm";

export interface ButtonProps extends ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: ButtonVariant;
  size?: ButtonSize;
  loading?: boolean;
  /** Label shown while loading (default keeps the children). */
  loadingLabel?: React.ReactNode;
  /** 16px icon rendered left of the label; replaced by a spinner while loading. */
  icon?: React.ReactNode;
}

export function buttonClasses(variant: ButtonVariant = "primary", size: ButtonSize = "md", className?: string) {
  const v = variant === "danger" ? "destructive-secondary" : variant;
  const destructive = v === "destructive" || v === "destructive-secondary";
  return cn(
    "inline-flex shrink-0 items-center justify-center rounded-full font-semibold whitespace-nowrap select-none",
    "transition-[background-color,border-color,color,box-shadow,translate] duration-(--duration-fast) ease-(--ease-standard)",
    "focus-visible:outline-2 focus-visible:outline-offset-2",
    destructive ? "focus-visible:outline-danger" : "focus-visible:outline-primary",
    "disabled:cursor-not-allowed [&_svg]:size-4 [&_svg]:shrink-0",
    {
      "bg-primary text-white shadow-[0_6px_18px_rgb(88_36_168/0.28)] hover:bg-primary-hover active:bg-primary-active disabled:bg-[#a78fcf] disabled:text-white disabled:shadow-none":
        v === "primary",
      "border border-border-strong bg-surface text-ink hover:bg-hover active:bg-[#e8e3ee] disabled:bg-surface disabled:text-faint":
        v === "secondary",
      "bg-transparent text-ink-2 hover:bg-hover hover:text-ink active:bg-[#e8e3ee] disabled:bg-transparent disabled:text-faint":
        v === "ghost",
      "bg-danger text-white hover:bg-danger-hover active:bg-danger-hover disabled:opacity-50": v === "destructive",
      "border border-danger-border bg-surface text-danger hover:bg-danger-bg active:bg-danger-bg disabled:opacity-50":
        v === "destructive-secondary",
      "h-auto rounded-sm px-0 text-primary underline-offset-4 hover:underline disabled:text-faint disabled:no-underline":
        v === "link",
    },
    v !== "link" && {
      "h-8 gap-1.5 px-3 text-sm": size === "sm",
      "h-9 gap-2 px-4 text-base": size === "md",
      "h-11 gap-2 px-6 text-base": size === "lg",
      "size-9 p-0": size === "icon",
      "size-8 p-0": size === "icon-sm",
    },
    v === "link" && "gap-1.5 text-base",
    className,
  );
}

export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", loading, loadingLabel, icon, disabled, children, type = "button", ...props }, ref) => (
    <button
      ref={ref}
      type={type}
      className={buttonClasses(variant, size, className)}
      disabled={disabled || loading}
      aria-busy={loading || undefined}
      {...props}
    >
      {loading ? <Loader2 className="animate-spin" aria-hidden strokeWidth={1.75} /> : icon}
      {loading && loadingLabel ? loadingLabel : children}
    </button>
  ),
);
Button.displayName = "Button";

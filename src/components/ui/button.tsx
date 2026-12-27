import { forwardRef, type ButtonHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";
import { Button as AstryxButton } from "@astryxdesign/core/Button";
import { textOf } from "@/lib/text-of";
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
    "inline-flex shrink-0 items-center justify-center rounded-md font-medium whitespace-nowrap select-none",
    "transition-[background-color,border-color,color,box-shadow,translate] duration-(--duration-fast) ease-(--ease-standard)",
    "focus-visible:outline-2 focus-visible:outline-offset-2",
    destructive ? "focus-visible:outline-danger" : "focus-visible:outline-primary",
    "disabled:cursor-not-allowed [&_svg]:size-4 [&_svg]:shrink-0",
    {
      "bg-primary text-on-primary hover:bg-primary-hover active:bg-primary-active disabled:opacity-50":
        v === "primary",
      "border border-border-strong bg-surface text-ink hover:bg-hover active:bg-pressed disabled:bg-surface disabled:text-faint":
        v === "secondary",
      "bg-transparent text-ink-2 hover:bg-hover hover:text-ink active:bg-pressed disabled:bg-transparent disabled:text-faint":
        v === "ghost",
      "bg-danger text-on-danger hover:bg-danger-hover active:bg-danger-hover disabled:opacity-50": v === "destructive",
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
    v !== "link" && "max-md:min-h-11",
    (size === "icon" || size === "icon-sm") && "max-md:min-w-11",
    className,
  );
}

/** Astryx Button with this app's variants and sizes. Links styled as buttons use `buttonClasses`. */
export const Button = forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", loading, loadingLabel, icon, disabled, children, type = "button", ...props }, ref) => {
    const content = loading && loadingLabel ? loadingLabel : children;
    const ariaLabel = props["aria-label"];
    const astryxVariant = variant === "primary" || variant === "destructive" ? variant : variant === "secondary" || variant === "danger" || variant === "destructive-secondary" ? "secondary" : "ghost";
    return (
      <AstryxButton
        ref={ref}
        type={type}
        {...props}
        label={ariaLabel ?? textOf(content).trim()}
        variant={astryxVariant}
        className={buttonClasses(variant, size, className)}
        isDisabled={disabled || loading}
        {...{ disabled: disabled || loading }} // the native attribute as well as aria-disabled
        aria-busy={loading || undefined}
        icon={loading ? <Loader2 className="animate-spin" aria-hidden strokeWidth={1.75} /> : icon}
      >
        {content}
      </AstryxButton>
    );
  },
);
Button.displayName = "Button";

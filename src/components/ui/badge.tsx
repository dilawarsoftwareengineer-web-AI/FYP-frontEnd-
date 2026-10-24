import { cn } from "@/lib/utils";

interface BadgeProps {
  children: React.ReactNode;
  variant?: "default" | "success" | "warning" | "error" | "info" | "emerald";
  className?: string;
}

export function Badge({ children, variant = "default", className }: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium",
        {
          "bg-surface border border-border text-primary-text": variant === "default",
          "bg-success/10 text-success border border-success/20": variant === "success",
          "bg-warning/10 text-warning border border-warning/20": variant === "warning",
          "bg-error/10 text-error border border-error/20": variant === "error",
          "bg-information/10 text-information border border-information/20":
            variant === "info",
          "bg-primary-emerald/10 text-primary-emerald border border-primary-emerald/20":
            variant === "emerald",
        },
        className
      )}
    >
      {children}
    </span>
  );
}

import { cn } from "@/lib/utils";

export type BadgeTone = "neutral" | "success" | "warning" | "danger" | "info";

const TONE: Record<BadgeTone, string> = {
  neutral: "bg-hover text-ink-2",
  success: "bg-success-bg text-success",
  warning: "bg-warning-bg text-warning",
  danger: "bg-danger-bg text-danger",
  info: "bg-info-bg text-info",
};
const DOT: Record<BadgeTone, string> = {
  neutral: "bg-faint",
  success: "bg-success",
  warning: "bg-warning-fill",
  danger: "bg-danger",
  info: "bg-info",
};

/** DESIGN_SPEC 3.7: status only, tinted bg + semantic text. `dot` renders the dense-table variant. */
export function Badge({
  tone = "neutral",
  dot,
  children,
  className,
}: {
  tone?: BadgeTone;
  dot?: boolean;
  children: React.ReactNode;
  className?: string;
}) {
  if (dot) {
    return (
      <span className={cn("inline-flex items-center gap-1.5 text-sm text-ink-2", className)}>
        <span className={cn("size-1.5 shrink-0 rounded-full", DOT[tone])} aria-hidden />
        {children}
      </span>
    );
  }
  return (
    <span
      className={cn(
        "inline-flex h-5 shrink-0 items-center rounded-sm px-1.5 text-xs font-medium whitespace-nowrap",
        TONE[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}

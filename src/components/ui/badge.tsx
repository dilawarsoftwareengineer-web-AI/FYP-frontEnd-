import { Badge as AstryxBadge } from "@astryxdesign/core/Badge";
import { cn } from "@/lib/utils";

export type BadgeTone = "neutral" | "success" | "warning" | "danger" | "info";

const DOT: Record<BadgeTone, string> = {
  neutral: "bg-faint",
  success: "bg-success",
  warning: "bg-warning-fill",
  danger: "bg-danger",
  info: "bg-info",
};

/** Status only. `dot` renders the dense-table variant: dot plus text, so colour is never the only cue. */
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
  return <AstryxBadge variant={tone === "danger" ? "error" : tone} label={children} className={className} />;
}

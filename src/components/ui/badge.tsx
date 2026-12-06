import { cn } from "@/lib/utils";

export type BadgeTone = "neutral" | "success" | "warning" | "danger" | "info";

export function Badge({ tone = "neutral", children, className }: { tone?: BadgeTone; children: React.ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center rounded px-2 py-0.5 text-xs font-medium",
        {
          "bg-page text-muted border border-border": tone === "neutral",
          "bg-success/10 text-success": tone === "success",
          "bg-warning/10 text-warning": tone === "warning",
          "bg-danger/10 text-danger": tone === "danger",
          "bg-primary/10 text-primary": tone === "info",
        },
        className,
      )}
    >
      {children}
    </span>
  );
}

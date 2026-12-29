import { cn } from "@/lib/utils";

/** Stands in for a company logo: businesses cannot upload one, so their initials are shown. */
export function Monogram({ name, className }: { name: string; className?: string }) {
  const initials = name
    .replace(/[^\p{L}\p{N} ]/gu, " ")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]!.toUpperCase())
    .join("");
  return (
    <span aria-hidden className={cn("flex size-10 shrink-0 items-center justify-center rounded-lg bg-primary-subtle font-display text-sm font-bold text-primary", className)}>
      {initials || "?"}
    </span>
  );
}

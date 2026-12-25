import Link from "next/link";
import { cn } from "@/lib/utils";

/** VentureBridge mark: two piers joined by a rising arch. */
export function LogoMark({ className }: { className?: string }) {
  return (
    <span className={cn("flex size-8 shrink-0 items-center justify-center rounded-md bg-navy text-white", className)} aria-hidden>
      <svg viewBox="0 0 24 24" className="size-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round">
        <path d="M3 18C5.5 9.5 18.5 9.5 21 6" />
        <path d="M7 12.4V18M16.5 9.6V18" />
        <circle cx="21" cy="6" r="1.4" fill="#b58aef" stroke="none" />
      </svg>
    </span>
  );
}

export function Logo({ tone = "dark", className }: { tone?: "dark" | "light"; className?: string }) {
  return (
    <Link
      href="/"
      className={cn("flex items-center gap-2.5 rounded-md font-display text-md font-bold tracking-tight", tone === "dark" ? "text-ink" : "text-white focus-visible:outline-white", className)}
    >
      <LogoMark className={tone === "light" ? "bg-white/12 ring-1 ring-white/20" : undefined} />
      <span>VentureBridge</span>
    </Link>
  );
}

import Link from "next/link";
import { Fragment } from "react";
import { ChevronRight } from "lucide-react";
import { cn } from "@/lib/utils";

export interface Crumb {
  label: string;
  /** Omit on the current (last) item. */
  href?: string;
}

/**
 * DESIGN_SPEC 3.15. text-sm; ancestors muted links; 14px chevron separators; current ink medium aria-current.
 * Middle items collapse to "..." below 640px when there are more than 2.
 */
export function Breadcrumbs({ items, className }: { items: Crumb[]; className?: string }) {
  if (items.length < 2) return null;
  const last = items.length - 1;
  return (
    <nav aria-label="Breadcrumb" className={cn("min-w-0", className)}>
      <ol className="flex min-w-0 items-center gap-1 text-sm">
        {items.map((c, i) => {
          const middle = i > 0 && i < last;
          return (
            <Fragment key={`${c.label}-${i}`}>
            {i === last && items.length > 2 && (
              <li className="flex items-center gap-1 sm:hidden" aria-hidden>
                <ChevronRight className="size-3.5 text-faint" strokeWidth={1.75} />
                <span className="text-muted">...</span>
              </li>
            )}
            <li className={cn("flex min-w-0 items-center gap-1", middle && items.length > 2 && "hidden sm:flex")}>
              {i > 0 && <ChevronRight className="size-3.5 shrink-0 text-faint" strokeWidth={1.75} aria-hidden />}
              {i === last ? (
                <span aria-current="page" className="truncate font-medium text-ink">{c.label}</span>
              ) : c.href ? (
                <Link href={c.href} className="truncate text-muted hover:text-ink hover:underline">{c.label}</Link>
              ) : (
                <span className="truncate text-muted">{c.label}</span>
              )}
            </li>
            </Fragment>
          );
        })}
      </ol>
    </nav>
  );
}

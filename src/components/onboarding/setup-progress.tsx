"use client";

import Link from "next/link";
import { Check } from "lucide-react";
import { buttonClasses } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface SetupStep {
  key: string;
  label: string;
  href: string;
  done: boolean;
}

/** Where a new account stands, from saved data only, with back and next. Hidden once every step is done. */
export function SetupProgress({ steps, current }: { steps: SetupStep[]; current: string }) {
  const done = steps.filter((s) => s.done).length;
  if (done === steps.length) return null;
  const at = steps.findIndex((s) => s.key === current);
  const back = at > 0 ? steps[at - 1] : null;
  const next = at >= 0 && at < steps.length - 1 ? steps[at + 1] : null;
  return (
    <nav aria-label="Account setup" className="mb-4 rounded-lg border border-border bg-surface p-4">
      <p className="text-sm font-medium text-ink">
        Account setup <span className="tabular font-normal text-muted">· {done} of {steps.length} steps complete</span>
      </p>
      <ol className="mt-3 flex flex-wrap gap-x-4 gap-y-1">
        {steps.map((s, i) => (
          <li key={s.key}>
            <Link
              href={s.href}
              aria-current={s.key === current ? "step" : undefined}
              className={cn(
                "flex min-h-9 items-center gap-1.5 border-b-2 text-sm hover:text-ink",
                s.key === current ? "border-primary font-semibold text-ink" : "border-transparent text-ink-2",
              )}
            >
              {s.done ? <Check className="size-4 text-success" aria-hidden /> : <span aria-hidden className="tabular text-muted">{i + 1}</span>}
              {s.label}
              <span className="sr-only">{s.done ? " (done)" : " (to do)"}</span>
            </Link>
          </li>
        ))}
      </ol>
      {(back || next) && (
        <div className="mt-3 flex flex-wrap justify-between gap-2">
          {back ? <Link href={back.href} className={buttonClasses("ghost", "sm")}>Back: {back.label}</Link> : <span />}
          {next && <Link href={next.href} className={buttonClasses("secondary", "sm")}>Next: {next.label}</Link>}
        </div>
      )}
    </nav>
  );
}

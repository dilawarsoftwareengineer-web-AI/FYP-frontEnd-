"use client";

import { useId, useState } from "react";
import { ChevronDown } from "lucide-react";
import { cn } from "@/lib/utils";

export type QA = [question: string, answer: string];

/** Accessible accordion: buttons with aria-expanded / aria-controls, one heading level per question. */
export function FaqAccordion({ items, headingLevel = 3 }: { items: QA[]; headingLevel?: 2 | 3 }) {
  const base = useId();
  const [open, setOpen] = useState<number | null>(null);
  const H = headingLevel === 2 ? "h2" : "h3";
  return (
    <div className="divide-y divide-border border-y border-border">
      {items.map(([q, a], i) => {
        const expanded = open === i;
        const btnId = `${base}-q${i}`;
        const panelId = `${base}-a${i}`;
        return (
          <div key={q}>
            <H className="m-0">
              <button
                type="button"
                id={btnId}
                aria-expanded={expanded}
                aria-controls={panelId}
                onClick={() => setOpen(expanded ? null : i)}
                className="flex min-h-12 w-full items-center justify-between gap-4 py-4 text-left text-md font-medium text-ink hover:text-primary focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary"
              >
                {q}
                <ChevronDown
                  className={cn("size-4 shrink-0 text-muted transition-transform motion-reduce:transition-none", expanded && "rotate-180")}
                  aria-hidden
                />
              </button>
            </H>
            <div id={panelId} role="region" aria-labelledby={btnId} hidden={!expanded} className="pb-4 text-md text-ink-2">
              {a}
            </div>
          </div>
        );
      })}
    </div>
  );
}

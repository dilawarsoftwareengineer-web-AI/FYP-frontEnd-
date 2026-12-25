"use client";

import Link from "next/link";
import { useRef } from "react";
import { cn } from "@/lib/utils";

export interface TabItem<V extends string = string> {
  value: V;
  label: React.ReactNode;
  /** Optional count shown after the label (text-xs muted, tabular). */
  count?: number | null;
  /** Render as a link (route-based tabs) instead of a button. */
  href?: string;
  disabled?: boolean;
}

function useRoving(n: number) {
  const refs = useRef<(HTMLElement | null)[]>([]);
  const onKeyDown = (e: React.KeyboardEvent, i: number) => {
    let next = -1;
    if (e.key === "ArrowRight") next = (i + 1) % n;
    else if (e.key === "ArrowLeft") next = (i - 1 + n) % n;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = n - 1;
    if (next >= 0) {
      e.preventDefault();
      refs.current[next]?.focus();
      refs.current[next]?.click();
    }
  };
  return { refs, onKeyDown };
}

/**
 * DESIGN_SPEC 3.6 underline tabs. role=tablist, roving tabindex, arrow keys, horizontal scroll on mobile.
 * Set `panels` only when the page renders panels, and pair them with `id={tabPanelId(idBase, value)}` and `aria-labelledby={tabId(idBase, value)}`.
 */
export function Tabs<V extends string>({
  items,
  value,
  onChange,
  label,
  idBase = "tabs",
  className,
  panels = false,
}: {
  items: TabItem<V>[];
  value: V;
  onChange?: (v: V) => void;
  label: string;
  idBase?: string;
  className?: string;
  panels?: boolean;
}) {
  const { refs, onKeyDown } = useRoving(items.length);
  return (
    <div role="tablist" aria-label={label} className={cn("no-scrollbar flex gap-5 overflow-x-auto border-b border-border", className)}>
      {items.map((t, i) => {
        const active = t.value === value;
        const cls = cn(
          "relative inline-flex h-10 shrink-0 items-center gap-1.5 whitespace-nowrap text-base font-medium transition-colors duration-(--duration-fast)",
          active ? "text-ink" : "text-muted hover:text-ink",
          "after:absolute after:inset-x-0 after:-bottom-px after:h-0.5 after:rounded-full",
          active && "after:bg-primary",
          t.disabled && "pointer-events-none opacity-50",
        );
        const inner = (
          <>
            {t.label}
            {t.count !== undefined && t.count !== null && <span className="tabular text-xs font-normal text-muted">{t.count}</span>}
          </>
        );
        const common = {
          role: "tab" as const,
          id: tabId(idBase, t.value),
          "aria-selected": active,
          // Only the selected tab has a panel in the DOM; pointing at a missing id is an ARIA error.
          "aria-controls": panels && active ? tabPanelId(idBase, t.value) : undefined,
          tabIndex: active ? 0 : -1,
          onKeyDown: (e: React.KeyboardEvent) => onKeyDown(e, i),
          className: cls,
        };
        return t.href ? (
          <Link key={t.value} href={t.href} ref={(el) => { refs.current[i] = el; }} {...common} onClick={() => onChange?.(t.value)}>
            {inner}
          </Link>
        ) : (
          <button key={t.value} type="button" ref={(el) => { refs.current[i] = el; }} disabled={t.disabled} {...common} onClick={() => onChange?.(t.value)}>
            {inner}
          </button>
        );
      })}
    </div>
  );
}

export const tabId = (base: string, v: string) => `${base}-tab-${v}`;
export const tabPanelId = (base: string, v: string) => `${base}-panel-${v}`;

/** DESIGN_SPEC 3.6 segmented control for view/period switches (e.g. Chart | Table, Table | Cards). */
export function SegmentedControl<V extends string>({
  items,
  value,
  onChange,
  label,
  size = "sm",
  className,
}: {
  items: { value: V; label: React.ReactNode; icon?: React.ReactNode }[];
  value: V;
  onChange: (v: V) => void;
  label: string;
  size?: "xs" | "sm";
  className?: string;
}) {
  const { refs, onKeyDown } = useRoving(items.length);
  return (
    <div role="radiogroup" aria-label={label} className={cn("inline-flex shrink-0 rounded-md bg-hover p-0.5", className)}>
      {items.map((it, i) => {
        const active = it.value === value;
        return (
          <button
            key={it.value}
            ref={(el) => { refs.current[i] = el; }}
            type="button"
            role="radio"
            aria-checked={active}
            tabIndex={active ? 0 : -1}
            onKeyDown={(e) => onKeyDown(e, i)}
            onClick={() => onChange(it.value)}
            className={cn(
              "inline-flex items-center gap-1.5 rounded-[5px] px-2.5 font-medium transition-colors duration-(--duration-fast) [&_svg]:size-4",
              size === "xs" ? "h-6 text-xs" : "h-7 text-sm",
              active ? "bg-surface text-ink shadow-xs" : "text-muted hover:text-ink",
            )}
          >
            {it.icon}
            {it.label}
          </button>
        );
      })}
    </div>
  );
}

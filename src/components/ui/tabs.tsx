"use client";

import Link from "next/link";
import { Tab, TabList } from "@astryxdesign/core/TabList";
import { SegmentedControl as AstryxSegmented, SegmentedControlItem } from "@astryxdesign/core/SegmentedControl";
import { textOf } from "@/lib/text-of";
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

/**
 * Astryx TabList using the ARIA tabs pattern.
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
  return (
    <TabList role="tablist" aria-label={label} value={value} onChange={(v) => onChange?.(v as V)} hasDivider overflow="scroll" className={cn("no-scrollbar", className)}>
      {items.map((t) => (
        <Tab
          key={t.value}
          value={t.value}
          label={textOf(t.label)}
          id={tabId(idBase, t.value)}
          panelId={panels && t.value === value ? tabPanelId(idBase, t.value) : undefined}
          href={t.href}
          as={t.href ? Link : undefined}
          endContent={t.count !== undefined && t.count !== null ? <span className="tabular text-xs text-muted">{t.count}</span> : undefined}
        />
      ))}
    </TabList>
  );
}

export const tabId = (base: string, v: string) => `${base}-tab-${v}`;
export const tabPanelId = (base: string, v: string) => `${base}-panel-${v}`;

/** Astryx SegmentedControl for view and period switches (e.g. Chart | Table). */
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
  return (
    <AstryxSegmented label={label} value={value} onChange={(v) => onChange(v as V)} size={size === "xs" ? "sm" : "md"} className={cn("shrink-0", className)}>
      {items.map((it) => (
        <SegmentedControlItem key={it.value} value={it.value} label={textOf(it.label)} icon={it.icon} />
      ))}
    </AstryxSegmented>
  );
}

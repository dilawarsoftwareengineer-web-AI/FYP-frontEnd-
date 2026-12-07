"use client";

import { SegmentedControl } from "@/components/ui/tabs";

export type Density = "compact" | "default";

/** Row density toggle for dense admin tables (DESIGN_SPEC 3.5: h-8 compact / h-10 default). */
export function DensityToggle({ value, onChange }: { value: Density; onChange: (v: Density) => void }) {
  return (
    <SegmentedControl
      label="Row density"
      size="xs"
      value={value}
      onChange={onChange}
      items={[
        { value: "default", label: "Default" },
        { value: "compact", label: "Compact" },
      ]}
    />
  );
}

/** Downloads rows as a CSV file (client-side, from records already loaded on the page). */
export function downloadCsv(filename: string, header: string[], rows: (string | number | null | undefined)[][]) {
  const esc = (v: string | number | null | undefined) => {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const body = [header, ...rows].map((r) => r.map(esc).join(",")).join("\n");
  const url = URL.createObjectURL(new Blob([body], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

const SEVERITY_RANK: Record<string, number> = { critical: 0, high: 1, medium: 2, low: 3 };
export const severityRank = (s: string | null | undefined) => SEVERITY_RANK[(s ?? "").toLowerCase()] ?? 4;

"use client";

import { useState } from "react";
import { Bar, Line } from "react-chartjs-2";
import { BarChart3, Download } from "lucide-react";
import type { ChartOptions } from "chart.js";
import type { ChartSeries } from "@/lib/api/types";
import { AXIS, DASHES, NEGATIVE, SERIES, applyChartTheme, formatFull, formatTick } from "@/lib/charts/setup";
import { useColorMode } from "@/lib/color-mode";
import { EmptyState } from "@/components/shared/states";
import { SegmentedControl } from "@/components/ui/tabs";
import { Button } from "@/components/ui/button";
import { cn, downloadBlob } from "@/lib/utils";

/** Number of labels that carry at least one real value. */
export function realPointCount(series: ChartSeries | null | undefined): number {
  if (!series) return 0;
  return series.labels.filter((_, i) => series.datasets.some((d) => d.data[i] !== null && d.data[i] !== undefined)).length;
}

export function hasChartData(series: ChartSeries | null | undefined, minPoints = 1): series is ChartSeries {
  return !!series && series.labels.length > 0 && realPointCount(series) >= minPoints;
}

function fyLabel(l: string | number): string {
  return typeof l === "number" && l > 1900 && l < 2200 ? `FY${l}` : String(l);
}

function toCsv(series: ChartSeries): string {
  const esc = (v: string) => (/[",\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
  const head = ["Period", ...series.datasets.map((d) => d.label + (series.unit ? ` (${series.unit})` : ""))];
  const rows = series.labels.map((l, i) => [fyLabel(l), ...series.datasets.map((d) => (d.data[i] ?? "").toString())]);
  return [head, ...rows].map((r) => r.map(esc).join(",")).join("\n");
}

/** FR-10.1: change between the latest two periods of the first dataset, in words. */
export function yearOnYear(series: ChartSeries | null | undefined): string | undefined {
  const points = (series?.labels ?? [])
    .map((label, i) => ({ label, value: series!.datasets[0]?.data[i] }))
    .filter((p): p is { label: string | number; value: number } => typeof p.value === "number");
  const [prev, last] = points.slice(-2);
  if (!last || !prev.value) return undefined;
  const change = ((last.value - prev.value) / Math.abs(prev.value)) * 100;
  return `Year on year: ${change >= 0 ? "up" : "down"} ${Math.abs(change).toFixed(1)}% (${fyLabel(prev.label)} to ${fyLabel(last.label)}).`;
}

/** Accessible HTML table alternative for a series (spec 5). */
export function SeriesTable({ series, title }: { series: ChartSeries; title: string }) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <caption className="sr-only">{title}</caption>
        <thead className="border-b border-border bg-subtle">
          <tr>
            <th scope="col" className="h-9 px-3 font-medium text-muted first:pl-0">Period</th>
            {series.datasets.map((d) => (
              <th key={d.label} scope="col" className="h-9 px-3 text-right font-medium text-muted">
                {d.label}
                {series.unit ? ` (${series.unit})` : ""}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {series.labels.map((l, i) => (
            <tr key={String(l)} className="border-b border-border last:border-b-0">
              <th scope="row" className="h-10 px-3 font-normal text-ink first:pl-0">{fyLabel(l)}</th>
              {series.datasets.map((d) => {
                const v = d.data[i];
                return (
                  <td key={d.label} className={cn("num tabular h-10 px-3", v === null || v === undefined ? "text-muted" : v < 0 ? "text-danger" : "text-ink")}>
                    {formatFull(v, series.unit)}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

/**
 * chart.js line/bar chart per DESIGN_SPEC 5, with a Chart | Table segmented toggle and an
 * insufficient-data state (fewer than `minPoints` real points; default 3) instead of a decorative chart.
 */
export function SeriesChart({
  series,
  type = "line",
  title,
  height = 260,
  minPoints = 3,
  insufficientMessage,
  ariaLabel,
  takeaway,
  csv,
  horizontal,
  stacked,
  projectedFrom,
  hideToggle,
}: {
  series: ChartSeries | null | undefined;
  type?: "line" | "bar";
  /** Used for the table caption, aria label and CSV filename. Visible title lives in the panel header. */
  title: string;
  /** Desktop height; mobile uses 200. */
  height?: number;
  minPoints?: number;
  insufficientMessage?: string;
  /** Describes the trend, e.g. "Revenue by fiscal year, FY2021 to FY2025, rising from PKR 18.1M to PKR 48.2M". */
  ariaLabel?: string;
  /** Optional one-line takeaway beneath the chart. */
  takeaway?: React.ReactNode;
  /** Adds a CSV download (admin analytics). */
  csv?: boolean;
  /** Horizontal bars (long category names). */
  horizontal?: boolean;
  stacked?: boolean;
  /** Label index from which line values are projections (dashed). */
  projectedFrom?: number;
  hideToggle?: boolean;
}) {
  const [view, setView] = useState<"chart" | "table">("chart");
  const { mode } = useColorMode();
  applyChartTheme(); // cheap; reads the theme currently on <html>
  if (!hasChartData(series, minPoints)) {
    return (
      <EmptyState
        bordered={false}
        icon={BarChart3}
        title="Insufficient data"
        description={insufficientMessage ?? `Add at least ${minPoints} fiscal years of records to see this chart.`}
      />
    );
  }
  const unit = series.unit;
  const single = series.datasets.length === 1;
  const data = {
    labels: series.labels.map(fyLabel),
    datasets: series.datasets.slice(0, 5).map((d, i) => {
      const color = SERIES[i % SERIES.length];
      if (type === "bar") {
        return {
          label: d.label,
          data: d.data,
          backgroundColor: single ? d.data.map((v) => ((v ?? 0) < 0 ? NEGATIVE : color)) : color,
          borderRadius: 2,
          maxBarThickness: 32,
          categoryPercentage: 0.7,
          barPercentage: 0.9,
        };
      }
      return {
        label: d.label,
        data: d.data,
        borderColor: color,
        backgroundColor: color,
        borderWidth: 2,
        borderDash: DASHES[i % DASHES.length],
        tension: 0,
        pointRadius: 0,
        pointHoverRadius: 4,
        spanGaps: false,
        segment:
          projectedFrom !== undefined
            ? { borderDash: (ctx: { p1DataIndex: number }) => (ctx.p1DataIndex >= projectedFrom ? [6, 4] : DASHES[i % DASHES.length]) }
            : undefined,
      };
    }),
  };
  const valueAxis = {
    beginAtZero: type === "bar",
    stacked,
    border: { display: false },
    ticks: { maxTicksLimit: 5, callback: (v: number | string) => formatTick(Number(v), unit) },
  };
  const catAxis = { stacked, grid: { display: false }, border: { color: AXIS }, ticks: { maxTicksLimit: 6, autoSkip: true } };
  const options = {
    indexAxis: horizontal ? ("y" as const) : ("x" as const),
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: !single },
      tooltip: {
        callbacks: {
          label: (ctx: { dataset: { label?: string }; parsed: { x: number | null; y: number | null } }) =>
            `${ctx.dataset.label ?? ""}: ${formatFull(horizontal ? ctx.parsed.x : ctx.parsed.y, unit)}`,
        },
      },
    },
    scales: horizontal ? { x: { ...valueAxis, grid: { display: true } }, y: catAxis } : { x: catAxis, y: valueAxis },
  };
  const first = series.labels[0];
  const lastL = series.labels[series.labels.length - 1];
  const label = ariaLabel ?? `${title}, ${fyLabel(first)} to ${fyLabel(lastL)}${unit ? `, in ${unit}` : ""}. Switch to table view for values.`;

  return (
    <figure className="min-w-0">
      {(!hideToggle || csv) && (
        <div className="mb-3 flex items-center justify-end gap-2">
          {csv && (
            <Button
              variant="ghost"
              size="sm"
              icon={<Download strokeWidth={1.75} aria-hidden />}
              onClick={() => downloadBlob(new Blob([toCsv(series)], { type: "text/csv" }), `${title.toLowerCase().replace(/[^a-z0-9]+/g, "-")}.csv`)}
            >
              CSV
            </Button>
          )}
          {!hideToggle && (
            <SegmentedControl
              label={`${title} view`}
              value={view}
              onChange={setView}
              items={[
                { value: "chart", label: "Chart" },
                { value: "table", label: "Table" },
              ]}
            />
          )}
        </div>
      )}
      {view === "chart" ? (
        <div className="relative h-[200px] md:h-(--chart-h)" style={{ ["--chart-h" as string]: `${height}px` }}>
          {type === "bar" ? (
            <Bar key={mode} role="img" aria-label={label} data={data as never} options={options as ChartOptions<"bar">} />
          ) : (
            <Line key={mode} role="img" aria-label={label} data={data as never} options={options as ChartOptions<"line">} />
          )}
        </div>
      ) : (
        <SeriesTable series={series} title={title} />
      )}
      {takeaway && <figcaption className="mt-3 text-sm text-muted">{takeaway}</figcaption>}
    </figure>
  );
}

/**
 * Panel + chart in one: header with title (units in title), optional description/actions, then SeriesChart.
 * Use inside dashboards: <ChartPanel title="Revenue (PKR, millions)" series={s} />.
 */
export function ChartPanel({
  title,
  description,
  actions,
  className,
  ...chart
}: React.ComponentProps<typeof SeriesChart> & { description?: React.ReactNode; actions?: React.ReactNode; className?: string }) {
  return (
    <section className={cn("min-w-0 rounded-lg border border-border bg-surface", className)}>
      <div className="flex flex-wrap items-start justify-between gap-2 px-4 pt-4 sm:px-5">
        <div className="min-w-0">
          <h2 className="text-md font-semibold text-ink">{title}</h2>
          {description && <p className="mt-0.5 text-sm text-muted">{description}</p>}
        </div>
        {actions && <div className="flex items-center gap-1">{actions}</div>}
      </div>
      <div className="p-4 pt-2 sm:p-5 sm:pt-2">
        <SeriesChart title={title} {...chart} />
      </div>
    </section>
  );
}

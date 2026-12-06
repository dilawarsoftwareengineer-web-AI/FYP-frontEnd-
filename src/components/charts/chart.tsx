"use client";

import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";
import { Bar, Line } from "react-chartjs-2";
import type { ChartSeries } from "@/lib/api/types";
import { EmptyState } from "@/components/shared/states";

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, Tooltip, Legend);

export const SERIES_COLORS = ["#2563EB", "#142D43", "#16805D", "#B7791F", "#64748B"];

export function hasChartData(series: ChartSeries | null | undefined): series is ChartSeries {
  return !!series && series.labels.length > 0 && series.datasets.some((d) => d.data.some((v) => v !== null));
}

/**
 * Chart.js line/bar chart with an accessible data-table alternative (MasterPrompt 3.7).
 * Renders an empty state instead of a decorative chart when there is no data.
 */
export function SeriesChart({
  series,
  type = "line",
  title,
  height = 260,
}: {
  series: ChartSeries | null | undefined;
  type?: "line" | "bar";
  title: string;
  height?: number;
}) {
  if (!hasChartData(series)) {
    return <EmptyState title="Insufficient data" description="Add financial records to see this chart." />;
  }
  const data = {
    labels: series.labels.map(String),
    datasets: series.datasets.map((d, i) => ({
      label: d.label,
      data: d.data,
      borderColor: SERIES_COLORS[i % SERIES_COLORS.length],
      backgroundColor: SERIES_COLORS[i % SERIES_COLORS.length],
      borderWidth: 2,
      pointRadius: 3,
      spanGaps: false,
    })),
  };
  const options = {
    responsive: true,
    maintainAspectRatio: false,
    animation: false as const,
    plugins: { legend: { display: series.datasets.length > 1, position: "bottom" as const } },
    scales: { y: { ticks: { font: { family: "Inter" } } }, x: { grid: { display: false } } },
  };
  return (
    <figure>
      <div style={{ height }} role="img" aria-label={`${title} chart`}>
        {type === "bar" ? <Bar data={data} options={options} /> : <Line data={data} options={options} />}
      </div>
      <details className="mt-2 text-sm">
        <summary className="cursor-pointer text-muted">View data table</summary>
        <div className="mt-2 overflow-x-auto">
          <table className="tabular w-full text-left text-sm">
            <caption className="sr-only">{title}</caption>
            <thead>
              <tr>
                <th scope="col" className="py-1 pr-4 font-medium">Period</th>
                {series.datasets.map((d) => (
                  <th key={d.label} scope="col" className="py-1 pr-4 font-medium">
                    {d.label}
                    {series.unit ? ` (${series.unit})` : ""}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {series.labels.map((l, i) => (
                <tr key={String(l)} className="border-t border-border">
                  <td className="py-1 pr-4">{String(l)}</td>
                  {series.datasets.map((d) => (
                    <td key={d.label} className="py-1 pr-4">
                      {d.data[i] === null || d.data[i] === undefined ? "Not available" : d.data[i]?.toLocaleString("en-PK")}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </figure>
  );
}

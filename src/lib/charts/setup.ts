/**
 * chart.js global defaults (DESIGN_SPEC section 5). Import once from any chart component.
 * Registers the controllers/elements VentureBridge uses so pages never call Chart.register themselves.
 */
import {
  ArcElement,
  BarController,
  BarElement,
  CategoryScale,
  Chart,
  Filler,
  Legend,
  LinearScale,
  LineController,
  LineElement,
  PointElement,
  Tooltip,
} from "chart.js";

Chart.register(
  CategoryScale, LinearScale, PointElement, LineElement, LineController, BarElement, BarController, ArcElement,
  Filler, Tooltip, Legend,
);

const reduce =
  typeof window !== "undefined" &&
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-reduced-motion: reduce)").matches;

const dark =
  typeof window !== "undefined" &&
  typeof window.matchMedia === "function" &&
  window.matchMedia("(prefers-color-scheme: dark)").matches;

Chart.defaults.font.family = "Inter, ui-sans-serif, system-ui, sans-serif";
Chart.defaults.font.size = 12;
Chart.defaults.color = dark ? "#C6C6C6" : "#474747"; // ticks and legend text, 6:1
Chart.defaults.borderColor = dark ? "#FFFFFF1A" : "#00000014"; // gridlines
Chart.defaults.maintainAspectRatio = false; // parent sets height: 240-320 desktop, 200 mobile
Chart.defaults.animation = reduce ? false : { duration: 250 };
Chart.defaults.plugins.legend.position = "bottom";
Chart.defaults.plugins.legend.align = "start";
Object.assign(Chart.defaults.plugins.legend.labels, { boxWidth: 8, boxHeight: 8, usePointStyle: true, padding: 16 });
Object.assign(Chart.defaults.plugins.tooltip, {
  backgroundColor: "#101323",
  titleColor: "#FFFFFF",
  bodyColor: "#E4E1EE",
  padding: 10,
  cornerRadius: 6,
  boxWidth: 8,
  boxHeight: 8,
  usePointStyle: true,
  mode: "index",
  intersect: false,
});

// canvas cannot read CSS tokens, so each mode has its own series colours
export const SERIES: readonly string[] = dark
  ? ["#B79AF0", "#5EC4B6", "#E0A458", "#F08AB4", "#9DB0C9"]
  : ["#5824A8", "#0F766E", "#B45309", "#BE185D", "#475569"];
export const DASHES: readonly number[][] = [[], [6, 4], [2, 3], [10, 3, 2, 3], [1, 2]];
export const NEGATIVE = dark ? "#F08A8A" : "#C24141";
export const AXIS = dark ? "#525252" : "#D4D4D4";
export const GRID = dark ? "#FFFFFF1A" : "#00000014";

export const pkr = (v: number, compact = false) =>
  "PKR " +
  new Intl.NumberFormat(
    "en-PK",
    compact ? { notation: "compact", maximumFractionDigits: 1 } : { maximumFractionDigits: 0 },
  ).format(v);

/** Compact tick formatter for a unit: "PKR" -> PKR 12.4M, "%" -> 45%, otherwise compact number. */
export function formatTick(v: number, unit?: string | null): string {
  if (unit === "PKR") return pkr(v, true);
  if (unit === "%") return `${Number(v.toFixed(1))}%`;
  return new Intl.NumberFormat("en-PK", { notation: "compact", maximumFractionDigits: 1 }).format(v);
}

/** Full tooltip formatter: PKR 12,450,000 / 45.0% / 1,234. */
export function formatFull(v: number | null | undefined, unit?: string | null): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "Not available";
  if (unit === "PKR") return (v < 0 ? "-" : "") + pkr(Math.abs(v));
  if (unit === "%") return `${v.toFixed(1)}%`;
  return new Intl.NumberFormat("en-PK", { maximumFractionDigits: 2 }).format(v);
}

export { Chart };

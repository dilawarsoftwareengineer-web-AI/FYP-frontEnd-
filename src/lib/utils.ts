import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const NOT_AVAILABLE = "Not available";

const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** Formats PKR amounts. Unknown values render as "Not available", never as zero. */
export function formatCurrency(amount: number | null | undefined, currency = "PKR"): string {
  if (!isNum(amount)) return NOT_AVAILABLE;
  return new Intl.NumberFormat("en-PK", { style: "currency", currency, maximumFractionDigits: 0 }).format(amount);
}

export function formatCompactCurrency(amount: number | null | undefined): string {
  if (!isNum(amount)) return NOT_AVAILABLE;
  return "PKR " + new Intl.NumberFormat("en-PK", { notation: "compact", maximumFractionDigits: 1 }).format(amount);
}

/** value is a percentage number (e.g. 12.5 => "12.5%"). */
export function formatPercentage(value: number | null | undefined, decimals = 1): string {
  if (!isNum(value)) return NOT_AVAILABLE;
  return `${value.toFixed(decimals)}%`;
}

/** value is a ratio 0..1 (e.g. 0.42 => "42%"). */
export function formatRatio(value: number | null | undefined, decimals = 0): string {
  if (!isNum(value)) return NOT_AVAILABLE;
  return `${(value * 100).toFixed(decimals)}%`;
}

export function formatNumber(value: number | null | undefined): string {
  if (!isNum(value)) return NOT_AVAILABLE;
  return new Intl.NumberFormat("en-PK").format(value);
}

export function formatDate(date: Date | string | null | undefined): string {
  if (!date) return NOT_AVAILABLE;
  const d = typeof date === "string" ? new Date(date) : date;
  if (Number.isNaN(d.getTime())) return NOT_AVAILABLE;
  return new Intl.DateTimeFormat("en-PK", { year: "numeric", month: "short", day: "numeric" }).format(d);
}

export function formatDateTime(date: Date | string | null | undefined): string {
  if (!date) return NOT_AVAILABLE;
  const d = typeof date === "string" ? new Date(date) : date;
  if (Number.isNaN(d.getTime())) return NOT_AVAILABLE;
  return new Intl.DateTimeFormat("en-PK", { dateStyle: "medium", timeStyle: "short" }).format(d);
}

export function formatRelativeTime(date: Date | string, now: Date = new Date()): string {
  const d = typeof date === "string" ? new Date(date) : date;
  const s = Math.floor((now.getTime() - d.getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  if (s < 604800) return `${Math.floor(s / 86400)}d ago`;
  return formatDate(d);
}

export function getInitials(name: string | null | undefined): string {
  if (!name) return "?";
  return name
    .split(/[\s@._-]+/)
    .filter(Boolean)
    .map((n) => n[0])
    .join("")
    .toUpperCase()
    .slice(0, 2);
}

export function truncate(str: string, length: number): string {
  return str.length <= length ? str : str.slice(0, length) + "...";
}

export function humanize(s: string | null | undefined): string {
  if (!s) return NOT_AVAILABLE;
  return s.replace(/_/g, " ").replace(/^\w/, (c) => c.toUpperCase());
}

/** Masks a CNIC like 35202-1234567-1 => 35202-*******-1 */
export function maskCnic(cnic: string | null | undefined): string {
  if (!cnic) return NOT_AVAILABLE;
  const m = /^(\d{5})-?(\d{7})-?(\d)$/.exec(cnic);
  return m ? `${m[1]}-*******-${m[3]}` : cnic;
}

export const CNIC_PATTERN = /^\d{5}-\d{7}-\d$/;

/** Password rule (FR-1.1/SEC-1): 8+ chars, upper, lower, digit, symbol. */
export function passwordIssues(pw: string): string[] {
  const issues: string[] = [];
  if (pw.length < 8) issues.push("at least 8 characters");
  if (!/[A-Z]/.test(pw)) issues.push("an uppercase letter");
  if (!/[a-z]/.test(pw)) issues.push("a lowercase letter");
  if (!/\d/.test(pw)) issues.push("a number");
  if (!/[^A-Za-z0-9]/.test(pw)) issues.push("a symbol");
  return issues;
}

export function downloadBlob(blob: Blob, filename: string) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.parentNode?.removeChild(a);
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

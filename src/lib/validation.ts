import type { BusinessProfileInput, FinancialRecord, InvestorProfileInput } from "@/lib/api/types";
import { CNIC_PATTERN } from "@/lib/utils";

export const SECTORS = [
  "Agriculture", "E-commerce", "Education", "Energy", "Fintech", "Food and Beverage", "Healthcare",
  "Logistics", "Manufacturing", "Media", "Real Estate", "Retail", "Software", "Textiles", "Tourism", "Other",
];

export const STAGES = ["early", "growth", "established"];
export const TIERS = [
  { value: "tier_1", label: "Tier 1" },
  { value: "tier_2", label: "Tier 2" },
  { value: "tier_3", label: "Tier 3" },
];

type Errors = Record<string, string>;

export function validateBusiness(f: BusinessProfileInput, requireCnic: boolean, now = new Date()): Errors {
  const e: Errors = {};
  if (!f.name || f.name.trim().length < 2) e.name = "Enter the business name.";
  if (!f.sector) e.sector = "Select a sector.";
  const year = f.year_established;
  const y = now.getFullYear();
  if (!year || year < 1900 || year > y) e.year_established = `Enter a year between 1900 and ${y}.`;
  if (f.funding_sought === null || f.funding_sought === undefined || !(f.funding_sought > 0))
    e.funding_sought = "Enter the funding amount sought (PKR).";
  if (requireCnic || f.owner_cnic) {
    if (!CNIC_PATTERN.test((f.owner_cnic ?? "").trim())) e.owner_cnic = "Use the format 12345-1234567-1.";
  }
  return e;
}

/** FR-2.2: required yearly fields; optional burn inputs; sane ranges. */
export function validateFinancial(r: FinancialRecord, now = new Date()): Errors {
  const e: Errors = {};
  const y = now.getFullYear();
  if (!Number.isInteger(r.year) || r.year < 1900 || r.year > y) e.year = `Year must be between 1900 and ${y}.`;
  const required: (keyof FinancialRecord)[] = ["revenue"];
  for (const k of required) {
    if (r[k] === null || r[k] === undefined || Number.isNaN(r[k])) e[k] = "Required.";
  }
  if (r.revenue !== null && r.revenue < 0) e.revenue = "Cannot be negative.";
  if (r.customers !== null && r.customers < 0) e.customers = "Cannot be negative.";
  if (r.prior_funding !== null && r.prior_funding < 0) e.prior_funding = "Cannot be negative.";
  if (r.monthly_expenses !== null && r.monthly_expenses < 0) e.monthly_expenses = "Cannot be negative.";
  if (r.profit_margin !== null && (r.profit_margin < -1000 || r.profit_margin > 1000)) e.profit_margin = "Between -1000 and 1000.";
  return e;
}

export function validateInvestor(p: InvestorProfileInput): Errors {
  const e: Errors = {};
  if (!p.display_name || p.display_name.trim().length < 2) e.display_name = "Enter a display name.";
  if (p.sectors.length === 0) e.sectors = "Select at least one sector.";
  if (p.stages.length === 0) e.stages = "Select at least one stage.";
  if (p.ticket_min === null || p.ticket_min < 0) e.ticket_min = "Enter a minimum ticket size.";
  if (p.ticket_max === null || p.ticket_max <= 0) e.ticket_max = "Enter a maximum ticket size.";
  if (p.ticket_min !== null && p.ticket_max !== null && p.ticket_min > p.ticket_max) e.ticket_max = "Maximum must be at least the minimum.";
  return e;
}

export function diffSnapshots(prev: Record<string, unknown> | undefined, cur: Record<string, unknown>) {
  const keys = new Set([...Object.keys(prev ?? {}), ...Object.keys(cur)]);
  const out: { field: string; before: unknown; after: unknown }[] = [];
  keys.forEach((k) => {
    const a = prev?.[k];
    const b = cur[k];
    if (JSON.stringify(a) !== JSON.stringify(b)) out.push({ field: k, before: a, after: b });
  });
  return out;
}


export const MAX_UPLOAD_BYTES = 10 * 1024 * 1024;
export const ALLOWED_TYPES = ["application/pdf", "image/jpeg", "image/png"];

export function checkFile(f: File): string | null {
  if (!ALLOWED_TYPES.includes(f.type)) return "Only PDF, JPG or PNG files are accepted.";
  if (f.size > MAX_UPLOAD_BYTES) return "File is larger than 10 MB.";
  return null;
}


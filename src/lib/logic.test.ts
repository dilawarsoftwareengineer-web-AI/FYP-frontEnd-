import { describe, expect, it } from "vitest";
import { canAccess, isActive, NAV, rolesForPath } from "./navigation";
import { checkFile, diffSnapshots, validateBusiness, validateFinancial, validateInvestor } from "./validation";
import { formatCurrency, formatRatio, maskCnic, NOT_AVAILABLE, passwordIssues } from "./utils";
import { mergeMessages } from "./messages";
import { containsPrivateData } from "./privacy";
import { backoffDelay } from "./ws/chat-socket";

describe("role navigation and access", () => {
  it("each role nav only contains accessible links", () => {
    for (const role of ["business", "investor", "admin"] as const) {
      for (const item of NAV[role]) expect(canAccess(role, item.href), `${role} ${item.href}`).toBe(true);
    }
  });
  it("blocks cross-role pages", () => {
    expect(canAccess("investor", "/dashboard/admin/users")).toBe(false);
    expect(canAccess("business", "/dashboard/compare")).toBe(false);
    expect(canAccess("investor", "/dashboard/financials")).toBe(false);
    expect(canAccess("admin", "/dashboard/admin/audit")).toBe(true);
    expect(canAccess("investor", "/dashboard/businesses/12")).toBe(true);
    expect(rolesForPath("/unknown")).toEqual([]);
  });
  it("isActive handles overview exact match", () => {
    expect(isActive("/dashboard/messages", "/dashboard")).toBe(false);
    expect(isActive("/dashboard/messages/4", "/dashboard/messages")).toBe(true);
  });
});

describe("validation", () => {
  const now = new Date("2026-06-01");
  it("business profile", () => {
    const ok = { name: "Acme", sector: "Software", year_established: 2020, funding_sought: 1000, business_type: "startup" as const, owner_cnic: "35202-1234567-1" };
    expect(validateBusiness(ok, true, now)).toEqual({});
    const bad = validateBusiness({ ...ok, name: "", year_established: 2030, funding_sought: 0, owner_cnic: "123" }, true, now);
    expect(Object.keys(bad).sort()).toEqual(["funding_sought", "name", "owner_cnic", "year_established"]);
    expect(validateBusiness({ ...ok, owner_cnic: "" }, false, now)).toEqual({});
  });
  it("financial record", () => {
    const rec = { year: 2025, revenue: 10, profit_margin: 5, growth_rate: 2, future_valuation: null, customers: 3, prior_funding: 0, monthly_expenses: null, cash_balance: null };
    expect(validateFinancial(rec, now)).toEqual({});
    const e = validateFinancial({ ...rec, revenue: null, profit_margin: 1500, year: 2027 }, now);
    expect(e.revenue).toBeDefined();
    expect(e.profit_margin).toBeDefined();
    expect(e.year).toBeDefined();
  });
  it("investor ticket range", () => {
    const p = { display_name: "Sara", sectors: ["Fintech"], stages: ["seed"], ticket_min: 500, ticket_max: 100, visibility: "verified_businesses" };
    expect(validateInvestor(p).ticket_max).toMatch(/at least/);
    expect(validateInvestor({ ...p, ticket_max: 1000 })).toEqual({});
  });
  it("upload file checks", () => {
    expect(checkFile(new File(["x"], "a.pdf", { type: "application/pdf" }))).toBeNull();
    expect(checkFile(new File(["x"], "a.exe", { type: "application/x-msdownload" }))).toMatch(/PDF/);
  });
  it("diffSnapshots", () => {
    expect(diffSnapshots({ a: 1, b: 2 }, { a: 1, b: 3, c: 4 })).toEqual([
      { field: "b", before: 2, after: 3 },
      { field: "c", before: undefined, after: 4 },
    ]);
  });
  it("password rule", () => {
    expect(passwordIssues("Abcdef1!")).toEqual([]);
    expect(passwordIssues("abc")).toHaveLength(4);
  });
});

describe("formatting", () => {
  it("never renders unknown values as zero", () => {
    expect(formatCurrency(null)).toBe(NOT_AVAILABLE);
    expect(formatRatio(undefined)).toBe(NOT_AVAILABLE);
    expect(formatRatio(0.425)).toBe("43%");
  });
  it("masks CNIC", () => {
    expect(maskCnic("35202-1234567-1")).toBe("35202-*******-1");
  });
});

describe("messaging and privacy", () => {
  it("mergeMessages dedupes and sorts", () => {
    const a = { msg_id: 2, sender_id: 1, sent_at: "2026-01-01T10:01:00Z", body: "b" };
    const b = { msg_id: 1, sender_id: 1, sent_at: "2026-01-01T10:00:00Z", body: "a" };
    expect(mergeMessages([a], [b, a]).map((m) => m.msg_id)).toEqual([1, 2]);
  });
  it("detects CNIC in assistant questions", () => {
    expect(containsPrivateData("my cnic is 35202-1234567-1")).toBe(true);
    expect(containsPrivateData("what is a term sheet?")).toBe(false);
  });
  it("backoff grows and caps", () => {
    expect(backoffDelay(0)).toBe(500);
    expect(backoffDelay(3)).toBe(4000);
    expect(backoffDelay(10, 15000)).toBe(15000);
  });
});

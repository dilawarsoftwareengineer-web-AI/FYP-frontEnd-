import { describe, expect, it } from "vitest";
import {
  NOT_AVAILABLE, cn, formatCompactCurrency, formatCurrency, formatDate, formatDateTime, formatNumber, formatPercentage,
  formatRatio, formatRelativeTime, getInitials, humanize, maskCnic, passwordIssues, truncate,
} from "@/lib/utils";

describe("formatters", () => {
  it("never turns an unknown value into zero", () => {
    for (const f of [formatCurrency, formatCompactCurrency, formatPercentage, formatRatio, formatNumber]) {
      expect(f(null)).toBe(NOT_AVAILABLE);
      expect(f(undefined)).toBe(NOT_AVAILABLE);
      expect(f(Number.NaN)).toBe(NOT_AVAILABLE);
    }
    expect(formatDate(null)).toBe(NOT_AVAILABLE);
    expect(formatDate("not a date")).toBe(NOT_AVAILABLE);
    expect(formatDateTime("")).toBe(NOT_AVAILABLE);
  });
  it("formats money, ratios and percentages", () => {
    expect(formatCurrency(1500)).toMatch(/1,500/);
    expect(formatCompactCurrency(15_000_000)).toMatch(/^PKR 15/);
    expect(formatPercentage(12.5)).toBe("12.5%");
    expect(formatRatio(0.42)).toBe("42%");
    expect(formatNumber(0)).toBe("0");
  });
  it("describes elapsed time", () => {
    const now = new Date("2026-06-10T12:00:00Z");
    const ago = (s: number) => formatRelativeTime(new Date(now.getTime() - s * 1000), now);
    expect(ago(10)).toBe("just now");
    expect(ago(120)).toBe("2m ago");
    expect(ago(7200)).toBe("2h ago");
    expect(ago(172800)).toBe("2d ago");
    expect(ago(30 * 86400)).toMatch(/2026/);
  });
  it("handles names, labels and identifiers", () => {
    expect(getInitials("demo.agri@example.com")).toBe("DA");
    expect(getInitials("")).toBe("?");
    expect(humanize("partially_verified")).toBe("Partially verified");
    expect(truncate("abcdef", 3)).toBe("abc...");
    expect(maskCnic("12345-6789012-3")).toBe("12345-*******-3");
    expect(maskCnic("abc")).toBe("abc");
    expect(cn("p-2", "p-4")).toBe("p-4");
  });
  it("lists every missing password rule", () => {
    expect(passwordIssues("")).toHaveLength(5);
    expect(passwordIssues("Aa1!aaaa")).toEqual([]);
  });
});

import { describe, expect, it } from "vitest";
import { adaptAlert, adaptAnalytics, adaptBusiness, adaptBusinessReviews, adaptChart, adaptNotification, mapPage } from "./adapters";

describe("adapters (backend shapes -> UI types)", () => {
  it("business_out", () => {
    const b = adaptBusiness({ id: 4, user_id: 9, name: "Acme", sector: "Software", funding_sought: "2500000.00", badge: "not_verified", tier: null, city: "Lahore", rating_count: 2 });
    expect(b).toMatchObject({ business_id: 4, user_id: 9, funding_sought: 2500000, badge: "not_verified", location: "Lahore", review_count: 2 });
    expect(b.trust_score).toBeNull();
  });
  it("chart_data series/points -> labels/datasets with gaps preserved", () => {
    const c = adaptChart({
      type: "burn",
      series: [
        { name: "Cash", points: [{ x: 2024, y: 10 }, { x: 2025, y: null }] },
        { name: "Runway", points: [{ x: 2025, y: 3.5 }] },
      ],
    });
    expect(c.labels).toEqual([2024, 2025]);
    expect(c.datasets).toEqual([
      { label: "Cash", data: [10, null] },
      { label: "Runway", data: [null, 3.5] },
    ]);
  });
  it("analytics insufficient data and string ROI", () => {
    const a = adaptAnalytics({ status: "insufficient_data", message: "Add data", success_prob: null, expected_roi: "Not available" });
    expect(a.insufficient_data).toBe(true);
    expect(a.expected_roi).toBeNull();
    expect(a.reasons).toEqual(["Add data"]);
  });
  it("reviews page with average", () => {
    const r = adaptBusinessReviews({ items: [{ id: 1, business_id: 2, stars: 4, text: "Good", created_at: "x" }], total: 1, average: 4, rating_count: 3 });
    expect(r.average).toBe(4);
    expect(r.count).toBe(3);
    expect(r.reviews[0].review_id).toBe(1);
  });
  it("fraud alert description from metric and z-score", () => {
    const a = adaptAlert({ id: 3, metric: "growth_rate", value: 900, zscore: 4.123, severity: "high", status: "open", created_at: "t" });
    expect(a.description).toBe("growth rate = 900 (z-score 4.12)");
  });
  it("notifications and mapPage", () => {
    const p = mapPage({ items: [{ id: 1, title: "T", is_read: true, created_at: "c" }], total: 5, page: 2, size: 1 }, adaptNotification);
    expect(p.total).toBe(5);
    expect(p.items[0]).toMatchObject({ notification_id: 1, read: true });
    expect(mapPage([{ id: 2 }], adaptNotification).total).toBe(1);
  });
});

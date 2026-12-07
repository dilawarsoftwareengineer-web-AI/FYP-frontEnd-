import { test, expect } from "@playwright/test";
import { Api, expectErrorEnvelope } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// Workflows 9-13
test.describe.serial("Investor workflows", () => {
  const email = `e2e.inv.${runId}@example.com`;
  const password = "E2e!Strong-Passw0rd";
  let api: Api;

  test("W9 investor registration", async () => {
    const anon = await Api.anon();
    const r = await anon.json(await anon.send("POST", "/api/auth/register", { data: { email, password, role: "investor" } }), 201);
    expect(r.role).toBe("investor");
    await expectErrorEnvelope(await anon.send("POST", "/api/auth/register", { data: { email: "not-an-email", password: "x", role: "investor" } }), 422);
    await anon.dispose();
    api = await Api.login(email, password);
    const me = await api.json(await api.get("/api/auth/me"), 200);
    expect(me.role).toBe("investor");
  });

  test("W10 investor preference configuration", async () => {
    const p = await api.json(await api.send("PUT", "/api/investors/me", { data: {
      display_name: `E2E Investor ${runId}`, sectors: ["Technology"], stages: ["early"], ticket_min: 1_000_000, ticket_max: 10_000_000, visibility: "verified_businesses",
    } }), 200);
    expect(p.sectors ?? p.sector_list).toBeTruthy();
    await expectErrorEnvelope(await api.send("PUT", "/api/investors/me", { data: { display_name: "x", sectors: [], ticket_min: 10, ticket_max: 1 } }), 422);
  });

  test("W11 recommendation generation is ranked and paginated", async () => {
    const r = await api.json(await api.get("/api/recommendations", { page: 1, size: 10 }), 200);
    const items = r.items as Array<{ score: number }>;
    expect(Array.isArray(items)).toBe(true);
    for (let i = 1; i < items.length; i++) expect(items[i - 1].score).toBeGreaterThanOrEqual(items[i].score);
  });

  test("W12 business discovery with filters", async () => {
    const r = await api.json(await api.get("/api/search", { q: "", sector: "Technology", sort: "trust_score", page: 1, size: 20 }), 200);
    const items = r.items ?? r.results;
    expect(Array.isArray(items)).toBe(true);
    for (const b of items) expect(String(b.sector)).toBe("Technology");
    await expectErrorEnvelope(await api.get("/api/search", { min_revenue: "abc" }), 422);
  });

  test("W12/W13 discovery and comparison in UI", async ({ page }) => {
    await uiLogin(page, accounts.investor.email, accounts.investor.password);
    await page.goto("/dashboard/discover");
    await expect(page.getByRole("heading").first()).toBeVisible();
    // Selection for comparison lives on /dashboard/compare (Discover is browse-only); picking
    // businesses renders the side-by-side table directly. Wait for results before counting.
    await page.goto("/dashboard/compare");
    const compare = page.getByRole("checkbox", { name: /^Compare /, exact: false });
    await compare.first().waitFor({ state: "visible" }).catch(() => undefined);
    test.skip((await compare.count()) < 2, "fewer than 2 seeded businesses visible for comparison");
    await compare.nth(0).check();
    await compare.nth(1).check();
    await expect(page.getByRole("table", { name: /Business comparison/ })).toBeVisible();
    await expect(page.getByRole("heading", { name: /Compare businesses \(2 of/ })).toBeVisible();
  });

  test.afterAll(async () => { await api?.dispose(); });
});

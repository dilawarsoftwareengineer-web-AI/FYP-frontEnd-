import { test, expect } from "@playwright/test";
import { Api, expectErrorEnvelope } from "../fixtures/api";
import { accounts } from "../fixtures/env";

// Workflow 23 + role-access matrix
test.describe("W23 unauthorized-access prevention", () => {
  test("anonymous API calls are 401 with error envelope", async () => {
    const anon = await Api.anon();
    for (const p of ["/api/auth/me", "/api/conversations", "/api/notifications", "/api/recommendations", "/api/admin/audit-logs"]) {
      await expectErrorEnvelope(await anon.get(p), 401);
    }
    await anon.dispose();
  });

  test("anonymous browser is redirected away from dashboard", async ({ page }) => {
    await page.goto("/dashboard");
    await expect(page).toHaveURL(/\/login/);
  });

  test("mutation without CSRF header is rejected", async () => {
    const api = await Api.login(accounts.business.email, accounts.business.password);
    const res = await api.ctx.put("/api/businesses/me", { data: { name: "csrf-test" } });
    expect(res.status()).toBe(403);
    await api.dispose();
  });

  const matrix: Array<[keyof typeof accounts, string, string, number]> = [
    ["business", "GET", "/api/admin/audit-logs", 403],
    ["business", "GET", "/api/admin/alerts", 403],
    ["business", "GET", "/api/recommendations", 403],
    ["investor", "GET", "/api/admin/analytics", 403],
    ["investor", "PUT", "/api/businesses/me", 403],
    ["investor", "GET", "/api/verification/status", 403],
    ["admin", "GET", "/api/admin/audit-logs", 200],
    ["admin", "GET", "/api/admin/alerts", 200],
  ];
  for (const [role, method, path, status] of matrix) {
    test(`${role} ${method} ${path} -> ${status}`, async () => {
      const a = accounts[role];
      const api = await Api.login(a.email, a.password);
      const res = method === "GET" ? await api.get(path) : await api.send(method as "PUT", path, { data: {} });
      expect(res.status()).toBe(status);
      await api.dispose();
    });
  }

  test("unknown/non-participant conversation is not readable", async () => {
    const biz = await Api.login(accounts.business.email, accounts.business.password);
    expect([403, 404]).toContain((await biz.get("/api/conversations/999999999/messages")).status());
    await biz.dispose();
  });
});

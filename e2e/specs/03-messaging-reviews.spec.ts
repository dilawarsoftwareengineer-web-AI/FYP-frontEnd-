import { test, expect, type Page } from "@playwright/test";
import { Api, expectErrorEnvelope } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

// Workflows 14-18. Requires the demo business & investor to be a matched pair (seed data).
async function openChat(page: Page, convId: number | string, passphrase: string) {
  await page.goto(`/dashboard/messages/${convId}`);
  const fields = page.getByLabel(/chat passphrase/i);
  const composer = page.getByRole("textbox", { name: /message/i });
  await expect(fields.first().or(composer)).toBeVisible({ timeout: 20_000 });
  if (await composer.isVisible()) return;
  for (const field of await fields.all()) await field.fill(passphrase);
  await page.getByRole("button", { name: /^(unlock|create chat key)$/i }).click();
  await expect(composer).toBeVisible({ timeout: 30_000 });
}

test.describe.serial("Messaging, reviews, moderation", () => {
  let inv: Api, biz: Api, admin: Api;
  let businessId: string | number, businessUserId: string | number, convId: string | number, reviewId: string | number;

  test.beforeAll(async () => {
    inv = await Api.login(accounts.investor.email, accounts.investor.password);
    biz = await Api.login(accounts.business.email, accounts.business.password);
    admin = await Api.login(accounts.admin.email, accounts.admin.password);
    const me = await biz.json(await biz.get("/api/auth/me"), 200);
    businessUserId = me.user_id ?? me.id;
    const prof = await biz.json(await biz.get("/api/businesses/me"), 200);
    businessId = prof.id ?? prof.business_id;
    // Establish the BR-8 match through the real introduction workflow (request -> accept).
    // A 409 means a request from an earlier run already exists; it must then be accepted.
    const req = await inv.send("POST", "/api/introductions", { data: { business_id: businessId, note: `e2e ${runId}` } });
    expect([201, 409]).toContain(req.status());
    const intros = await biz.json(await biz.get("/api/introductions"), 200);
    const mine = (intros.items as { id: number; investor_name: string; status: string }[]).find((i) => i.status !== "declined");
    expect(mine, "introduction from demo investor").toBeTruthy();
    if (mine!.status === "pending") {
      await biz.json(await biz.send("POST", `/api/introductions/${mine!.id}/respond`, { data: { decision: "accept" } }), 200);
    }
  });

  test("W14 matched-party conversation creation", async () => {
    const c = await inv.json(await inv.send("POST", "/api/conversations", { data: { counterpart_id: businessUserId } }), 201);
    convId = c.conv_id ?? c.id;
    const list = await inv.json(await inv.get("/api/conversations"), 200);
    expect((list.items ?? list).some((x: { id?: unknown; conv_id?: unknown }) => String(x.id ?? x.conv_id) === String(convId))).toBe(true);
  });

  test("W15 real-time messaging between two browser sessions", async ({ browser }) => {
    const ctxA = await browser.newContext(), ctxB = await browser.newContext();
    const a = await ctxA.newPage(), b = await ctxB.newPage();
    await uiLogin(a, accounts.investor.email, accounts.investor.password);
    await uiLogin(b, accounts.business.email, accounts.business.password);
    // End-to-end chat: each side unlocks (or creates) its key. Seeded demo keys use the sign-in password.
    await openChat(b, convId, accounts.business.password);
    await openChat(a, convId, accounts.investor.password);
    const text = `hello from e2e ${runId}`;
    await a.getByRole("textbox", { name: /message/i }).fill(text);
    await a.getByRole("button", { name: /send/i }).click();
    await expect(b.getByText(text)).toBeVisible({ timeout: 15_000 }); // pushed via WS, no reload
    // FR-8.4: what the server returns holds no readable text.
    const history = await inv.json(await inv.get(`/api/conversations/${convId}/messages`), 200);
    expect(JSON.stringify(history)).not.toContain(text);
    await ctxA.close(); await ctxB.close();
  });

  test("W16 rating and review submission (pending)", async () => {
    await expectErrorEnvelope(await inv.send("POST", `/api/businesses/${businessId}/reviews`, { data: { stars: 7, text: "x" } }), 422);
    const r = await inv.json(await inv.send("POST", `/api/businesses/${businessId}/reviews`, { data: { stars: 4, text: `Solid team ${runId}` } }), 201);
    expect(r.status).toBe("pending");
    reviewId = r.review_id;
    // business may not review
    expect((await biz.send("POST", `/api/businesses/${businessId}/reviews`, { data: { stars: 5, text: "self" } })).status()).toBe(403);
  });

  test("W17 administrator moderation approves review", async () => {
    const before = await admin.json(await admin.get(`/api/businesses/${businessId}/reviews`), 200);
    const m = await admin.json(await admin.send("PATCH", `/api/admin/moderation/${reviewId}`, { data: { action: "approve", reason: "Approved during e2e moderation check" } }), 200);
    expect(m).toBeTruthy();
    const after = await admin.json(await admin.get(`/api/businesses/${businessId}/reviews`), 200);
    expect(after.items.length).toBe(before.items.length + 1);
  });

  test("W18 rating aggregation and tier recalculation", async () => {
    const r = await inv.json(await inv.get(`/api/businesses/${businessId}/reviews`), 200);
    const stars = r.items.map((x: { stars: number }) => x.stars);
    const avg = stars.reduce((s: number, v: number) => s + v, 0) / stars.length;
    expect(Number(r.average)).toBeCloseTo(avg, 1);
    const p = await inv.json(await inv.get(`/api/businesses/${businessId}`), 200);
    expect(p).toHaveProperty("tier");
  });

  test.afterAll(async () => { await Promise.all([inv, biz, admin].map((x) => x?.dispose())); });
});

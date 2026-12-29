/**
 * Specification 7.4: two investors with different preferences, the feed's state surviving a visit to a
 * business, and a message answered between two browsers. Synthetic accounts; needs the seeded demo data.
 */
import { expect, test, type Page } from "@playwright/test";
import { Api } from "../fixtures/api";
import { accounts, runId } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

const password = `Vb!e2e-${runId}-inv`;
const bilal = { email: `e2e.bilal.${runId}@example.com`, display_name: `Bilal Capital ${runId}`, sectors: ["Agritech", "Fintech"],
  stages: ["early", "growth"], ticket_min: 1_000_000, ticket_max: 100_000_000 };
const sana = { email: `e2e.sana.${runId}@example.com`, display_name: `Sana Ventures ${runId}`, sectors: ["Healthtech"],
  stages: ["early"], ticket_min: 5_000, ticket_max: 25_000 };
type Investor = typeof bilal;

async function register({ email, ...profile }: Investor) {
  const anon = await Api.anon();
  await anon.json(await anon.send("POST", "/api/auth/register", { data: { email, password, role: "investor" } }), 201);
  await anon.dispose();
  const api = await Api.login(email, password);
  await api.json(await api.send("PUT", "/api/investors/me", { data: { ...profile, visibility: "verified_businesses" } }), 200);
  return api;
}

const feed = (page: Page) => page.getByRole("region", { name: "Recommended businesses" });
const scrolled = (page: Page) => page.evaluate(() => Math.max(window.scrollY, ...[...document.querySelectorAll("*")].map((e) => e.scrollTop)));

test.describe.configure({ mode: "serial", timeout: 150_000 });

let first: Api;
let second: Api;

test.beforeAll(async () => {
  first = await register(bilal);
  second = await register(sana);
});
test.afterAll(async () => { await Promise.all([first?.dispose(), second?.dispose()]); });

test("each investor lands on a feed built from their own preferences", async ({ page, browser }) => {
  await uiLogin(page, bilal.email, password);
  await expect(page).toHaveURL(/\/dashboard\/recommendations/);
  await expect(page.getByRole("heading", { name: "Discovery Feed" })).toBeVisible();
  await expect(page.getByText(/Based on: .*Agritech.*Fintech/i)).toBeVisible();
  const best = await first.json(await first.get("/api/recommendations", { page: 1, size: 10 }), 200);
  expect(best.items.length, "seeded verified businesses match").toBeGreaterThan(0);
  await expect(feed(page).getByRole("link", { name: best.items[0].name }).first()).toBeVisible();
  await page.screenshot({ path: test.info().outputPath("investor-1-feed.png"), fullPage: true });

  const other = await browser.newContext();
  const b = await other.newPage();
  await uiLogin(b, sana.email, password);
  await expect(b.getByText(/Based on: .*Healthtech/i)).toBeVisible();
  await expect(b.getByText(/Based on:/)).not.toContainText(/Agritech|Fintech/);
  await b.screenshot({ path: test.info().outputPath("investor-2-feed.png"), fullPage: true });
  await other.close();
});

test("search, sort and scroll survive opening a business and going back", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 420 });
  await uiLogin(page, bilal.email, password);
  await page.getByLabel("Search matches").fill("DEMO");
  await page.getByLabel("Sort by").selectOption("name");
  // Both at once: the sort change must not drop the search typed just before it.
  await expect(page).toHaveURL(/(?=.*q=DEMO)(?=.*sort=name)/);
  const links = feed(page).getByRole("link", { name: /^View / });
  await expect(links.first()).toBeVisible();
  await links.last().scrollIntoViewIfNeeded();
  const before = await scrolled(page);
  expect(before).toBeGreaterThan(0);
  await links.last().click();
  await expect(page).toHaveURL(/\/dashboard\/businesses\/\d+/);
  await page.goBack();
  await expect(page.getByLabel("Search matches")).toHaveValue("DEMO");
  await expect(page.getByLabel("Sort by")).toHaveValue("name");
  await expect.poll(async () => Math.abs((await scrolled(page)) - before)).toBeLessThan(80);

  await links.first().click();
  await page.getByRole("tab", { name: "Financials" }).click();
  await page.getByRole("tab", { name: "Verification" }).click();
  await page.screenshot({ path: test.info().outputPath("investor-business-verification.png"), fullPage: true });
  await page.getByRole("navigation", { name: /breadcrumb/i }).getByRole("link", { name: "Discovery Feed" }).click();
  await expect(page).toHaveURL(/q=DEMO/);
  await expect(page.getByLabel("Search matches")).toHaveValue("DEMO");

  await page.reload();
  await expect(page.getByLabel("Search matches")).toHaveValue("DEMO");
});

test("an investor's message is answered, and another investor cannot read it", async ({ page, browser }) => {
  const business = await Api.login(accounts.business.email, accounts.business.password);
  const profile = await business.json(await business.get("/api/businesses/me"), 200);
  const me = await business.json(await business.get("/api/auth/me"), 200);
  const match = await first.json(await first.get("/api/recommendations", { page: 1, size: 50 }), 200);
  expect(match.items.map((r: { business_id: number }) => r.business_id)).toContain(profile.id);
  const conv = await first.json(await first.send("POST", "/api/conversations", { data: { counterpart_id: me.user_id } }), 201);
  const id = conv.conv_id ?? conv.id;

  const other = await browser.newContext();
  const owner = await other.newPage();
  await uiLogin(owner, accounts.business.email, accounts.business.password);
  await uiLogin(page, bilal.email, password);
  const composer = (p: Page) => p.getByRole("textbox", { name: /message/i });
  const open = async (p: Page, passphrase: string) => {
    await p.goto(`/dashboard/messages/${id}`);
    const fields = p.getByLabel(/chat passphrase/i);
    await expect(fields.first().or(composer(p))).toBeVisible({ timeout: 20_000 });
    if (!(await composer(p).isVisible())) {
      for (const field of await fields.all()) await field.fill(passphrase);
      await p.getByRole("button", { name: /^(unlock|create chat key)$/i }).click();
    }
    await expect(composer(p)).toBeVisible({ timeout: 30_000 });
  };
  await open(owner, accounts.business.password);
  await open(page, password);
  await open(owner, accounts.business.password); // again: the investor had no chat key the first time
  const send = async (from: Page, to: Page, text: string) => {
    await composer(from).fill(text);
    const started = Date.now();
    await from.getByRole("button", { name: /send/i }).click();
    await expect(to.getByText(text)).toBeVisible({ timeout: 15_000 });
    const elapsed = Date.now() - started;
    test.info().annotations.push({ type: "delivery-ms", description: String(elapsed) });
    expect(elapsed, "NFR-P4: an online message arrives within 2 s").toBeLessThan(2000);
  };
  await send(page, owner, `question from the investor ${runId}`);
  await send(owner, page, `answer from the business ${runId}`);
  await page.screenshot({ path: test.info().outputPath("investor-chat.png"), fullPage: true });

  expect([403, 404]).toContain((await second.get(`/api/conversations/${id}/messages`)).status());
  await other.close();
  await business.dispose();
});

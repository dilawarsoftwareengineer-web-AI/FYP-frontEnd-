// Not a test spec (outside e2e/specs). Run: node scripts/capture-screenshots.mjs (needs both servers + E2E_* env)
import { chromium } from "@playwright/test";
const BASE = process.env.E2E_BASE_URL ?? "http://localhost:3000";
const OUT = "docs/screenshots";
const pw = process.env.E2E_PASSWORD;
const pub = ["/", "/how-it-works", "/for-businesses", "/for-investors", "/login", "/register"];
const roles = {
  business: { email: process.env.E2E_BUSINESS_EMAIL, pages: ["/dashboard", "/dashboard/business-profile", "/dashboard/financials", "/dashboard/verification", "/dashboard/analytics", "/dashboard/assistant", "/dashboard/messages"] },
  investor: { email: process.env.E2E_INVESTOR_EMAIL, pages: ["/dashboard", "/dashboard/recommendations", "/dashboard/discover", "/dashboard/portfolio"] },
  admin: { email: process.env.E2E_ADMIN_EMAIL, pages: ["/dashboard", "/dashboard/admin", "/dashboard/admin/verification", "/dashboard/admin/users", "/dashboard/admin/audit", "/dashboard/admin/fraud"] },
};
const slug = (p) => (p === "/" ? "home" : p.replace(/^\//, "").replace(/\//g, "_"));
async function shot(page, name) { await page.waitForLoadState("networkidle").catch(() => {}); await page.screenshot({ path: `${OUT}/${name}.png`, fullPage: true }); }
(async () => {
  const b = await chromium.launch();
  for (const w of [390, 1440]) {
    const ctx = await b.newContext({ viewport: { width: w, height: 900 } }); const p = await ctx.newPage();
    for (const u of pub) { await p.goto(BASE + u); await shot(p, `public_${slug(u)}_${w}`); }
    await ctx.close();
    for (const [role, r] of Object.entries(roles)) {
      const c = await b.newContext({ viewport: { width: w, height: 900 } }); const pg = await c.newPage();
      await pg.goto(BASE + "/login"); await pg.getByLabel("Email").fill(r.email); await pg.getByLabel("Password", { exact: true }).fill(pw);
      await pg.getByRole("button", { name: /log in/i }).click(); await pg.waitForURL(/dashboard/);
      for (const u of r.pages) { await pg.goto(BASE + u); console.log(role, u, pg.url()); await shot(pg, `${role}_${slug(u)}_${w}`); }
      await c.close();
    }
  }
  await b.close();
})();

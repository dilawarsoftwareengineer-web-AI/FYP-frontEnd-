import { test, expect, type Page } from "@playwright/test";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

/** Screenshot tour for design review. Runs only when VB_SCREENS_DIR names a folder. */
const out = process.env.VB_SCREENS_DIR;
const widths = [390, 1440];
const tours = {
  public: ["/", "/explore", "/how-it-works", "/for-businesses", "/for-investors", "/about", "/faq", "/contact", "/login", "/register", "/forgot-password"],
  business: ["/dashboard", "/dashboard/business-profile", "/dashboard/financials", "/dashboard/verification", "/dashboard/analytics", "/dashboard/interested-investors", "/dashboard/messages", "/dashboard/reviews", "/dashboard/settings"],
  investor: ["/dashboard", "/dashboard/discover", "/dashboard/recommendations", "/dashboard/investor-profile", "/dashboard/portfolio", "/dashboard/compare", "/dashboard/rankings"],
  admin: ["/dashboard/admin", "/dashboard/admin/verification", "/dashboard/admin/users", "/dashboard/admin/analytics", "/dashboard/admin/audit"],
} as const;

async function capture(page: Page, role: string, paths: readonly string[], width: number, suffix = "") {
  const overflow: string[] = [];
  for (const path of paths) {
    await page.goto(path);
    await expect(page.getByRole("main").first()).toBeVisible({ timeout: 20_000 });
    await page.waitForLoadState("networkidle").catch(() => {}); // a page with a live socket never goes idle
    const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
    if (extra > 1) overflow.push(`${path} +${extra}px`);
    await page.screenshot({ path: `${out}/${role}${path.replace(/\//g, "_") || "_home"}-${width}${suffix}.png`, fullPage: true });
  }
  expect(overflow, "pages wider than the window").toEqual([]);
}

test.describe("screenshot tour", () => {
  test.skip(!out, "set VB_SCREENS_DIR to capture screenshots");
  for (const width of widths) {
    for (const [role, paths] of Object.entries(tours)) {
      test(`${role} at ${width}px`, async ({ page }) => {
        test.setTimeout(240_000);
        await page.setViewportSize({ width, height: 900 });
        if (role !== "public") {
          const who = accounts[role as "business" | "investor" | "admin"];
          await uiLogin(page, who.email, who.password);
        }
        await capture(page, role, paths, width);
      });
    }
  }
  for (const [role, paths] of Object.entries(tours)) {
    test(`${role} in the dark theme`, async ({ page }) => {
      test.setTimeout(240_000);
      await page.addInitScript(() => localStorage.setItem("vb.theme", "dark"));
      await page.setViewportSize({ width: 1440, height: 900 });
      if (role !== "public") {
        const who = accounts[role as "business" | "investor" | "admin"];
        await uiLogin(page, who.email, who.password);
      }
      await capture(page, role, paths, 1440, "-dark");
    });
  }
});

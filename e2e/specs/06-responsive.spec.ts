import { test, expect } from "@playwright/test";
import { accounts } from "../fixtures/env";
import { uiLogin, expectNoHorizontalOverflow } from "../fixtures/ui";

const widths = [360, 390, 768, 1024, 1440, 1920];
const publicPages = ["/", "/explore", "/how-it-works", "/login", "/register", "/forgot-password"];
const dashPages = ["/dashboard", "/dashboard/business-profile", "/dashboard/verification", "/dashboard/analytics", "/dashboard/messages", "/dashboard/notifications", "/dashboard/settings", "/dashboard/assistant"];

for (const w of widths) {
  test.describe(`viewport ${w}px`, () => {
    test.use({ viewport: { width: w, height: 900 } });

    for (const p of publicPages) {
      test(`public ${p}`, async ({ page }, info) => {
        const resp = await page.goto(p);
        expect(resp?.status()).toBeLessThan(400);
        await expectNoHorizontalOverflow(page);
        await page.screenshot({ path: info.outputPath(`public${p.replace(/\//g, "_")}-${w}.png`), fullPage: true });
      });
    }

    test("business dashboard pages", async ({ page }, info) => {
      await uiLogin(page, accounts.business.email, accounts.business.password);
      for (const p of dashPages) {
        await page.goto(p);
        await expect(page.getByRole("main")).toBeVisible();
        await expectNoHorizontalOverflow(page);
        await page.screenshot({ path: info.outputPath(`dash${p.replace(/\//g, "_")}-${w}.png`), fullPage: true });
      }
    });
  });
}

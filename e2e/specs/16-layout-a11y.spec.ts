import { writeFileSync, mkdirSync } from "node:fs";
import { createRequire } from "node:module";
import { test, expect, type Page } from "@playwright/test";
import { accounts } from "../fixtures/env";
import { uiLogin } from "../fixtures/ui";

/** Layout at more widths (720px stands for 200% zoom of a 1440px window) and an automated WCAG A/AA scan
 *  in both themes. Runs only with the screenshot tour. An automated scan does not replace manual testing. */
const out = process.env.VB_SCREENS_DIR;
const axe = createRequire(__filename).resolve("axe-core/axe.min.js");
const tours = {
  public: ["/", "/how-it-works", "/about", "/faq", "/contact", "/login", "/register"],
  business: ["/dashboard", "/dashboard/business-profile", "/dashboard/financials", "/dashboard/verification", "/dashboard/analytics", "/dashboard/messages", "/dashboard/reviews"],
  investor: ["/dashboard", "/dashboard/discover", "/dashboard/investor-profile", "/dashboard/compare"],
  admin: ["/dashboard/admin", "/dashboard/admin/verification", "/dashboard/admin/users", "/dashboard/admin/analytics"],
} as const;
type Role = keyof typeof tours;

async function open(page: Page, path: string) {
  await page.goto(path);
  await expect(page.getByRole("main").first()).toBeVisible({ timeout: 20_000 });
  await page.waitForLoadState("networkidle").catch(() => {});
}

async function signIn(page: Page, role: Role) {
  if (role !== "public") await uiLogin(page, accounts[role].email, accounts[role].password);
}

test.describe("layout and accessibility", () => {
  test.skip(!out, "set VB_SCREENS_DIR to run");
  for (const [role, paths] of Object.entries(tours) as [Role, readonly string[]][]) {
    test(`${role} does not scroll sideways at 720 to 1920px`, async ({ page }) => {
      test.setTimeout(480_000);
      await signIn(page, role);
      const overflow: string[] = [];
      for (const path of paths) {
        await open(page, path);
        for (const width of [720, 768, 1024, 1366, 1920]) {
          await page.setViewportSize({ width, height: width === 720 ? 450 : 900 });
          await page.waitForTimeout(150);
          const extra = await page.evaluate(() => document.documentElement.scrollWidth - document.documentElement.clientWidth);
          if (extra > 1) overflow.push(`${path} at ${width}: +${extra}px`);
        }
      }
      expect(overflow).toEqual([]);
    });
    for (const theme of ["light", "dark"]) {
      test(`${role} passes the automated scan in the ${theme} theme`, async ({ page }) => {
        test.setTimeout(480_000);
        await page.addInitScript((t) => localStorage.setItem("vb.theme", t), theme);
        await page.emulateMedia({ reducedMotion: "reduce" });
        await signIn(page, role);
        const found: { path: string; id: string; impact: string; count: number; example: string; detail: string }[] = [];
        for (const path of paths) {
          await open(page, path);
          await page.addScriptTag({ path: axe });
          const result = await page.evaluate(async () => {
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            const r = await (window as any).axe.run(document, { runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"] } });
            // eslint-disable-next-line @typescript-eslint/no-explicit-any
            return r.violations.map((v: any) => ({ id: v.id, impact: v.impact, count: v.nodes.length, example: v.nodes[0].target.join(" "), detail: v.nodes[0].failureSummary }));
          });
          found.push(...result.map((v: Omit<(typeof found)[number], "path">) => ({ path, ...v })));
        }
        mkdirSync(out!, { recursive: true });
        writeFileSync(`${out}/axe-${role}-${theme}.json`, JSON.stringify(found, null, 2));
        expect(found.map((f) => `${f.path} ${f.id} x${f.count}`)).toEqual([]);
      });
    }
  }
});

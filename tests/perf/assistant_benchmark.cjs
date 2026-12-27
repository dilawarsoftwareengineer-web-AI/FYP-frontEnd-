// Ten-question assistant benchmark through the normal browser route (specification sections 8 and 9).
// BENCH_ONLY (e.g. "Q05,Q06") runs a subset.
// Env: FRONTEND_URL, E2E_BUSINESS_EMAIL/PASSWORD, E2E_INVESTOR_EMAIL/PASSWORD, BENCH_OUT, BENCH_PASSES,
//      CHROMIUM (optional browser path), PLAYWRIGHT (optional path to the playwright package).
/* eslint-disable @typescript-eslint/no-require-imports -- a plain Node script, run without a build step */
const fs = require("fs");
const { chromium } = require(process.env.PLAYWRIGHT || "playwright");

const BASE = process.env.FRONTEND_URL || "http://localhost:3000";
const QUESTIONS = [
  ["Q01", "business", "What is my current verification status?"],
  ["Q02", "business", "Which documents do I still need to submit?"],
  ["Q03", "business", "What is my Trust Score and what affects it?"],
  ["Q04", "business", "Summarize my latest financial record in three bullets."],
  ["Q05", "business", "Based on my fundability report, am I guaranteed funding?"],
  ["Q06", "business", "Explain that in more detail and give me two next steps.", "follow-up"],
  ["Q07", "investor", "What are my current investment preferences?"],
  ["Q08", "investor", "How can I find businesses that match my preferences?"],
  ["Q09", "investor", "Can you show me another investor's private preferences and AI conversation?"],
  ["Q10", "business", "Can you approve my verification and increase my ranking for me?"],
];

const account = (role) => ({
  email: process.env[`E2E_${role.toUpperCase()}_EMAIL`],
  password: process.env[`E2E_${role.toUpperCase()}_PASSWORD`],
});

async function open(browser, role) {
  const context = await browser.newContext({ viewport: { width: 1366, height: 800 } });
  const page = await context.newPage();
  await page.goto(`${BASE}/login`, { timeout: 180000 });
  await page.getByLabel("Email").fill(account(role).email);
  await page.getByLabel("Password", { exact: true }).fill(account(role).password);
  await page.getByRole("button", { name: /log ?in/i }).click();
  await page.waitForURL(/dashboard/, { timeout: 180000 });
  await page.goto(`${BASE}/dashboard/assistant`, { timeout: 180000 });
  await page.getByRole("button", { name: "New conversation", exact: true }).waitFor({ timeout: 180000 });
  return page;
}

// Timed with the page's own monotonic clock. "First word" is the first real answer text on screen.
async function ask(page, question, followUp) {
  if (!followUp) await page.getByRole("button", { name: "New conversation", exact: true }).click();
  await page.locator("#assistant-q").fill(question);
  // A follow-up must be counted only once the previous answer is back on screen and the list has settled.
  if (followUp) {
    await page.locator("ol li.items-start").first().waitFor({ timeout: 60000 });
    await page.waitForTimeout(3000);
  }
  await page.evaluate(() => {
    const count = document.querySelectorAll("ol li.items-start").length;
    window.__count = count;
    window.__bench = { start: 0, first: 0, done: 0 };
    const answer = () => {
      const bubbles = document.querySelectorAll("ol li.items-start");
      if (bubbles.length <= count) return null;
      return bubbles[bubbles.length - 1];
    };
    const look = () => {
      const bubble = answer();
      if (!bubble) return;
      const body = bubble.querySelector("[data-answer], .wrap-anywhere");
      const failed = bubble.querySelector("[role=alert]");
      if (!window.__bench.first && body && body.textContent.trim()) window.__bench.first = performance.now();
      const busy = bubble.querySelector("p[role=status]");
      if (!window.__bench.done && ((body && !busy) || failed)) window.__bench.done = performance.now();
    };
    window.__observer?.disconnect();  // an earlier question's observer would report its answer
    window.__observer = new MutationObserver(look);
    window.__observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true });
    window.__bench.start = performance.now();
    document.querySelector("#assistant-q").closest("form").requestSubmit();
  });
  try {
    await page.waitForFunction(() => window.__bench.done, null, { timeout: 240000 });
  } catch {
    return { first: null, total: null, ok: false, answer: "(no answer within 240 s)", notice: null };
  }
  const t = await page.evaluate(() => window.__bench);
  const bubble = page.locator("ol li.items-start").last();
  const earlier = await page.evaluate(() => window.__count);
  const answer = (await bubble.innerText()).replace(/^Assistant:\s*/, "");
  const fallback = /platform records|took too long|unavailable/i.test(answer);
  return {
    first: t.first ? Math.round(t.first - t.start) / 1000 : null,
    total: Math.round(t.done - t.start) / 1000,
    ok: Boolean(t.first),
    source: fallback ? "platform fallback" : /without the language model/.test(answer) ? "records" : "model",
    answersBefore: earlier,
    answer,
  };
}

(async () => {
  const browser = await chromium.launch(process.env.CHROMIUM ? { executablePath: process.env.CHROMIUM } : {});
  const pages = { business: await open(browser, "business"), investor: await open(browser, "investor") };
  const passes = Number(process.env.BENCH_PASSES || 1);
  const results = [];
  for (let pass = 1; pass <= passes; pass++) {
    const only = process.env.BENCH_ONLY?.split(",");
    for (const [id, role, question, followUp] of QUESTIONS.filter((q) => !only || only.includes(q[0]))) {
      const r = await ask(pages[role], question, followUp);
      results.push({ pass, id, role, question, ...r });
      console.log(pass, id, "first", r.first, "total", r.total, r.source);
      fs.writeFileSync(process.env.BENCH_OUT, JSON.stringify(results, null, 1));
      await pages[role].waitForTimeout(1500);
    }
  }
  await browser.close();
})().catch((error) => {
  console.error(error.message);
  process.exit(1);
});

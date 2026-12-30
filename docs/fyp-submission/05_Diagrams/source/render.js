/* eslint-disable @typescript-eslint/no-require-imports -- a CommonJS build tool run by node directly */
// DOT / SVG sources -> PNG images. Needs @viz-js/viz (set VIZ_DIR to its node_modules) and the repo's Playwright.
const fs = require("fs");
const path = require("path");
const ROOT = path.resolve(__dirname, "../../../..");
const { chromium } = require(require.resolve("playwright", { paths: [ROOT] }));
const Viz = require(require.resolve("@viz-js/viz", { paths: [process.env.VIZ_DIR || ROOT] }));

(async () => {
  const viz = await Viz.instance();
  const out = path.join(__dirname, "..", "images");
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch(process.env.PW_CHROMIUM_PATH ? { executablePath: process.env.PW_CHROMIUM_PATH } : {});
  const page = await browser.newPage({ deviceScaleFactor: 2.5 });
  for (const f of fs.readdirSync(__dirname).filter((n) => /\.(dot|svg)$/.test(n))) {
    const src = fs.readFileSync(path.join(__dirname, f), "utf8");
    let svg = src;
    if (f.endsWith(".dot")) {
      svg = viz.renderString(src, { format: "svg", engine: f.startsWith("context") ? "neato" : "dot" });
      fs.writeFileSync(path.join(out, f.replace(".dot", ".svg")), svg);
    }
    await page.setContent(`<body style="margin:0;background:#fff;display:inline-block">${svg.slice(svg.indexOf("<svg"))}</body>`);
    await page.locator("svg").screenshot({ path: path.join(out, f.replace(/\.(dot|svg)$/, ".png")) });
    console.log(f);
  }
  await browser.close();
})();

// Renders the pictures shown when someone shares a link to the site (site/img/og.png, 1200×630)
// and the banner at the top of the README (site/img/banner-light.png and banner-dark.png).
//     node site/tools/og.js
const { chromium } = require("playwright");
const path = require("path");
const img = (name) => path.join(__dirname, "..", "img", name);
(async () => {
  const browser = await chromium.launch();
  const shots = [["og.html", "", 1200, 630, "og.png"], ["banner.html", "", 1800, 840, "banner-light.png"],
                 ["banner.html", "#dark", 1800, 840, "banner-dark.png"]];
  for (const [file, hash, width, height, out] of shots) {
    const page = await browser.newPage({ viewport: { width, height }, deviceScaleFactor: 1 });
    await page.goto("file://" + path.join(__dirname, file) + hash);
    await page.evaluate(() => document.fonts.ready);
    await page.waitForTimeout(300);
    await page.screenshot({ path: img(out) });
    await page.close();
    console.log("site/img/" + out);
  }
  await browser.close();
})();

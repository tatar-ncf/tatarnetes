const { test, expect } = require("@playwright/test");

const shots = process.env.SHOTS; // a directory for screenshots

// Nothing may leave the site, and nothing may fail in the console.
const outside = [];
test.beforeEach(async ({ page, baseURL }) => {
  page.on("request", (r) => {
    const url = r.url();
    if (!url.startsWith(new URL("/", baseURL).href) && !url.startsWith("blob:") && !url.startsWith("data:")) outside.push(url);
  });
  page.on("pageerror", (e) => outside.push(e.message));
});
test.afterEach(() => expect(outside.splice(0)).toEqual([]));

const open = async (page, id) => {
  await page.goto(`labs/index.html#${id}`);
  await expect(page.locator("#check")).toBeEnabled();
};

const type = async (page, command) => {
  await page.locator("#line").fill(command);
  await page.locator("#line").press("Enter");
  await expect(page.locator("#screen")).toHaveAttribute("aria-busy", "false", { timeout: 60_000 });
};

const edit = (page, from, to) =>
  page.locator("#file").evaluate((area, [a, b]) => { area.value = area.value.replace(a, b); }, [from, to]);

const check = async (page, verdict, text) => {
  await page.locator("#check").click();
  await expect(page.locator("#result")).toHaveClass(verdict);
  await expect(page.locator("#result")).toContainText(text);
};

const shot = async (page, name) => {
  if (shots) await page.screenshot({ path: `${shots}/${name}.png` });
};

test("scripts: three scripts, with Tab", async ({ page }) => {
  await open(page, "scripts");
  await type(page, "ayda get pods -n bazaar");
  await check(page, "fail", "Cyrillic, Latin, Arabic");
  await type(page, "ayda күрсәт кузаклар -n bazaar");
  await expect(page.locator("#screen")).toContainText("kubectl get pods -n bazaar");
  await type(page, "export AYDA_ALIF=latin");

  const line = page.locator("#line");
  await line.fill("");
  await line.pressSequentially("ayda kür");
  await line.press("Tab");
  await expect(line).toHaveValue("ayda kürsät ");
  await line.pressSequentially("kuz");
  await line.press("Tab");
  await expect(line).toHaveValue("ayda kürsät kuzak");
  await expect(page.locator("#candidates")).toContainText("kuzaklar");
  await line.pressSequentially("lar -n bazaar");
  await line.press("Enter");
  await expect(page.locator("#screen")).toHaveAttribute("aria-busy", "false");
  await check(page, "fail", "in: Arabic");

  await type(page, "export AYDA_ALIF=arab");
  await type(page, "ayda сүзлек");
  const words = await page.locator("#screen").innerText();
  const command = words.match(/(ayda \p{Script=Arabic}[^→]*?)\s+→\s+kubectl get pods/u)[1];
  await type(page, `${command} -n bazaar`);
  await shot(page, "lab-scripts");
  await check(page, "pass", "Done.");
  await expect(page.locator("#exercises li").first()).toHaveClass("done");
});

test("explain: a wrong field, found with аңлат", async ({ page }) => {
  await open(page, "explain");
  await type(page, "ayda кулла -f web.yaml -n bazaar");
  await expect(page.locator("#screen")).toContainText('unknown field "spec.replica"');
  await check(page, "fail", "no deployment web");
  await type(page, "ayda аңлат урнаштыру.spec");
  await expect(page.locator("#screen")).toContainText("replicas");
  await edit(page, "replica:", "replicas:");
  await type(page, "ayda кулла -f web.yaml -n bazaar");
  await check(page, "fail", "of 3 replicas ready");
  await type(page, "sleep 20");
  await type(page, "ayda күрсәт кузаклар -n bazaar");
  await shot(page, "lab-explain");
  await check(page, "pass", "Done.");
});

test("breakglass: refused, then let through with a reason", async ({ page }) => {
  await open(page, "breakglass");
  await type(page, "ayda күпәйт урнаштыру web --replicas=5 -n shop");
  await expect(page.locator("#screen")).toContainText('Today is Sabantuy: changes in namespace "shop" are frozen');
  await check(page, "fail", "annotation is missing");
  await type(page, 'ayda annotate урнаштыру web tatar-ncf.github.io/break-glass="INC-42: payments down" -n shop');
  await type(page, "ayda күпәйт урнаштыру web --replicas=5 -n shop");
  await type(page, "sleep 20");
  await shot(page, "lab-breakglass");
  await check(page, "pass", "Done.");
});

test("breakglass: lifting the freeze is not the way", async ({ page }) => {
  await open(page, "breakglass");
  await type(page, "ayda label мәйдан shop tatar-ncf.github.io/change-freeze-");
  await type(page, "ayda күпәйт урнаштыру web --replicas=5 -n shop");
  await type(page, "sleep 20");
  await check(page, "fail", "no longer frozen");
});

test("warn: a warning instead of a refusal", async ({ page }) => {
  await open(page, "warn");
  await type(page, "ayda күпәйт урнаштыру web --replicas=3 -n bazaar");
  await check(page, "fail", "not \"warn\"");
  await type(page, "ayda label мәйдан bazaar tatar-ncf.github.io/change-freeze=warn");
  await check(page, "fail", "met the warning");
  await type(page, "ayda күпәйт урнаштыру web --replicas=4 -n bazaar");
  await expect(page.locator("#screen")).toContainText("Warning: ");
  await shot(page, "lab-warn");
  await check(page, "pass", "Done.");
});

test("race: menu loses its time to a readiness probe", async ({ page }) => {
  test.setTimeout(180_000);
  await open(page, "race");
  await type(page, "ayda сабантуй web api menu -n bazaar --yes");
  await expect(page.locator("#screen")).toContainText("The winner is web");
  await check(page, "fail", "slowest deployment took");
  await edit(page, "initialDelaySeconds: 30", "initialDelaySeconds: 2");
  await type(page, "ayda кулла -f menu.yaml -n bazaar");
  await type(page, "sleep 30");
  await check(page, "fail", "menu was not a race");
  await type(page, "ayda сабантуй web api menu -n bazaar --yes");
  await shot(page, "lab-race");
  await check(page, "pass", "Done.");
});

test("start over brings the exercise back", async ({ page }) => {
  await open(page, "explain");
  await edit(page, "replica:", "replicas:");
  await type(page, "ayda кулла -f web.yaml -n bazaar");
  await page.locator("#reset").click();
  await expect(page.locator("#file")).toHaveValue(/replica: 3/);
  await expect(page.locator("#screen")).toHaveText("");
  await check(page, "fail", "no deployment web");
});

test("a phone shows the labs without a sideways scroll", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 740 });
  for (const id of ["scripts", "race"]) {
    await open(page, id);
    await type(page, "ayda сүзлек");
    expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(375);
    await page.locator("#title").scrollIntoViewIfNeeded();
    await shot(page, `phone-${id}`);
  }
});

test("every page of the site opens and its links lead somewhere", async ({ page, request, baseURL }) => {
  const seen = new Set();
  const queue = [new URL("index.html", baseURL).href];
  while (queue.length > 0) {
    const url = queue.shift();
    if (seen.has(url)) continue;
    seen.add(url);
    const answer = await request.get(url);
    expect(answer.status(), url).toBe(200);
    if (!url.endsWith(".html")) continue;
    await page.goto(url);
    const { links, broken, wide } = await page.evaluate(() => ({
      links: [...document.querySelectorAll("a[href], img[src]")].map((e) => e.href || e.src),
      broken: [...document.querySelectorAll('a[href^="#"]')].map((a) => decodeURIComponent(a.hash.slice(1))).filter((id) => id && !document.getElementById(id) && !location.pathname.includes("/labs/")),
      wide: document.documentElement.scrollWidth > innerWidth,
    }));
    expect(broken, url).toEqual([]);
    expect(wide, `${url} scrolls sideways`).toBe(false);
    for (const link of links) {
      const clean = link.split("#")[0];
      if (clean.startsWith(new URL("/", url).href)) queue.push(clean);
    }
  }
  expect(seen.size).toBeGreaterThan(12);
  await page.goto("handbook/index.html");
  await shot(page, "handbook");
});

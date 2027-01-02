/**
 * Reader-access regressions for contrast, keyboard focus, sideways-scrolling
 * areas, live-demo loading panels, and glossary links.
 *
 * check-contrast.py compares design tokens. This file measures the text a
 * reader actually sees, after the cascade, in both themes. It covers solid
 * backgrounds only: text over a gradient or picture is skipped, not passed.
 */
import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { readFileSync } from "node:fs";
import { createServer } from "node:net";
import { after, before, test } from "node:test";
import { chromium } from "playwright";
import { loadFunctionalPaths, root } from "../scripts/release-qa-inventory.mjs";

let server;
let browser;
let base;

const freePort = () => new Promise((resolve, reject) => {
  const probe = createServer().once("error", reject);
  probe.listen(0, "127.0.0.1", () => {
    const { port } = probe.address();
    probe.close(() => resolve(port));
  });
});

before(async () => {
  const port = await freePort();
  base = `http://127.0.0.1:${port}`;
  const python = process.env.PYTHON || (process.platform === "win32" ? "py" : "python3");
  server = spawn(python, ["-m", "http.server", String(port), "--bind", "127.0.0.1"], {
    cwd: root, stdio: "ignore",
  });
  await once(server, "spawn");
  for (let attempt = 0; ; attempt += 1) {
    try {
      if ((await fetch(base)).ok) break;
    } catch { /* The server is still starting. */ }
    assert.ok(attempt < 50, "preview server did not start");
    await new Promise((resolve) => setTimeout(resolve, 100));
  }
  browser = await chromium.launch();
});

after(async () => {
  await browser?.close();
  server?.kill();
});

async function openPage(options = {}) {
  const context = await browser.newContext({
    viewport: { width: 1280, height: 900 }, reducedMotion: "reduce", ...options,
  });
  await context.addInitScript(() => {
    try {
      sessionStorage.setItem("okh-capability-transition-2026-09-29", "dismissed");
    } catch { /* Sandboxed frames have no storage. */ }
  });
  await context.route((url) => url.origin !== base, (route) => route.abort());
  return { context, page: await context.newPage() };
}

function measureContrast() {
  const canvas = Object.assign(document.createElement("canvas"), { width: 1, height: 1 });
  const paint = canvas.getContext("2d", { willReadFrequently: true });
  const parsed = new Map();
  const rgba = (value) => {
    if (!parsed.has(value)) {
      paint.clearRect(0, 0, 1, 1);
      paint.fillStyle = value;
      paint.fillRect(0, 0, 1, 1);
      const [r, g, b, a] = paint.getImageData(0, 0, 1, 1).data;
      parsed.set(value, [r, g, b, a / 255]);
    }
    return parsed.get(value);
  };
  const over = (top, under, alpha = top[3]) => (
    [0, 1, 2].map((i) => top[i] * alpha + under[i] * (1 - alpha))
  );
  const luminance = (color) => {
    const [r, g, b] = color.map((channel) => {
      const value = channel / 255;
      return value <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
    });
    return 0.2126 * r + 0.7152 * g + 0.0722 * b;
  };
  const backdrop = (element) => {
    const layers = [];
    for (let node = element; node; node = node.parentElement) {
      const style = getComputedStyle(node);
      if (style.backgroundImage !== "none") return null;
      const color = rgba(style.backgroundColor);
      if (color[3] > 0) layers.push(color);
      if (color[3] === 1) break;
      if (style.position === "fixed" || style.position === "absolute") return null;
    }
    if (!layers.length || layers.at(-1)[3] < 1) return null;
    return layers.reverse().reduce((under, top) => over(top, under), [0, 0, 0]);
  };

  const failures = new Set();
  let measured = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const element = walker.currentNode.parentElement;
    const text = walker.currentNode.textContent.trim();
    if (!/[\p{L}\p{N}]/u.test(text) || element.closest("svg, script, style, noscript, [disabled]")) continue;
    if (!element.checkVisibility({ opacityProperty: true, visibilityProperty: true })) continue;
    if (element.closest(".sr-only")) continue;
    const under = backdrop(element);
    if (!under) continue;
    const style = getComputedStyle(element);
    let alpha = rgba(style.color)[3];
    for (let node = element; node; node = node.parentElement) alpha *= Number(getComputedStyle(node).opacity);
    const ink = over(rgba(style.color), under, alpha);
    const [light, dark] = [luminance(ink), luminance(under)].sort((a, b) => b - a);
    const ratio = (light + 0.05) / (dark + 0.05);
    const size = Number.parseFloat(style.fontSize);
    const large = size >= 24 || (size >= 18.66 && Number(style.fontWeight) >= 700);
    measured += 1;
    if (ratio < (large ? 3 : 4.5)) {
      failures.add(`${ratio.toFixed(2)}:1 ${element.tagName.toLowerCase()}.${element.className} "${text.slice(0, 40)}"`);
    }
  }
  return { measured, failures: [...failures] };
}

for (const colorScheme of ["light", "dark"]) {
  test(`visible text on every public page is readable in ${colorScheme} mode`, async () => {
    const queue = loadFunctionalPaths();
    assert.ok(queue.length > 40, "public page inventory is unexpectedly short");
    const problems = [];
    let measured = 0;
    await Promise.all(Array.from({ length: 4 }, async () => {
      const { context, page } = await openPage({ colorScheme });
      while (queue.length) {
        const path = queue.shift();
        await page.goto(`${base}${path}`, { waitUntil: "load" });
        await page.evaluate(() => document.querySelectorAll("details").forEach((item) => { item.open = true; }));
        const result = await page.evaluate(measureContrast);
        measured += result.measured;
        problems.push(...result.failures.map((failure) => `${path} ${failure}`));
      }
      await context.close();
    }));
    assert.ok(measured > 5000, `only ${measured} text runs were measured`);
    assert.deepEqual(problems, []);
  });
}

// Glee-fully shares theme.css. Its pages keep data-theme="light" and switch to
// dark by the device setting or a saved data-color-scheme choice.
const GLEE_FIXTURE = `<!doctype html><html lang="en"><head><title>Glee fixture</title>
  <link rel="stylesheet" href="/assets/css/theme.css"></head><body class="glee-main">
  <header class="site-header"><div class="site-specials--glee"><p>Sparkle text</p></div></header>
  <main><section class="content-section"><h2>Page heading</h2><p>Page text <a href="#a">link</a></p>
  <a class="btn btn-quiet" href="#b">Quiet button</a><a class="btn btn-secondary" href="#c">Second button</a>
  <p class="arcade-embed-note">Note <a href="#d">note link</a></p>
  <span class="okh-search-result-cat">Category</span></section>
  <section class="ko-fi-section"><h2>Support heading</h2><p>Support text</p></section>
  <section class="askjamie-hero--universe"><p class="eyebrow">Eyebrow</p><p class="hero-subtitle">Subtitle</p>
  <p class="hero-tagline">Tagline</p></section><div class="askjamie-paper"></div></main></body></html>`;

for (const [name, colorScheme, saved] of [
  ["the device setting", "dark", ""], ["a saved choice", "light", "dark"],
]) {
  test(`Glee-fully text is readable in dark mode from ${name}`, async () => {
    const { context, page } = await openPage({ colorScheme });
    await page.route(`${base}/glee-fixture/`, (route) => route.fulfill({ contentType: "text/html", body: GLEE_FIXTURE }));
    await page.goto(`${base}/glee-fixture/`);
    await page.evaluate((scheme) => {
      document.documentElement.dataset.theme = "light";
      if (scheme) document.documentElement.dataset.colorScheme = scheme;
    }, saved);
    const body = await page.evaluate(() => getComputedStyle(document.body).backgroundImage);
    assert.equal(body, "none", "the light page gradient is still behind the text");
    const paper = await page.locator(".askjamie-paper").evaluate((node) => getComputedStyle(node).backgroundColor);
    assert.equal(paper, "rgb(42, 39, 36)");
    const { measured, failures } = await page.evaluate(measureContrast);
    assert.ok(measured >= 14, `only ${measured} text runs were measured`);
    assert.deepEqual(failures, []);
    await context.close();
  });
}

test("a saved light choice keeps Glee-fully light on a dark device", async () => {
  const { context, page } = await openPage({ colorScheme: "dark" });
  await page.route(`${base}/glee-fixture/`, (route) => route.fulfill({ contentType: "text/html", body: GLEE_FIXTURE }));
  await page.goto(`${base}/glee-fixture/`);
  await page.evaluate(() => Object.assign(document.documentElement.dataset, { theme: "light", colorScheme: "light" }));
  const pageColor = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
  assert.equal(pageColor, "rgb(246, 242, 238)", "Glee-fully shows its own cream page");
  await context.close();
});

test("links in article text are underlined", async () => {
  const { context, page } = await openPage();
  for (const path of ["first-diagram-is-a-liar", "bpmn-for-cookies", "3-years-with-chatgpt"]) {
    await page.goto(`${base}/writings/${path}/`);
    const links = await page.locator(".article-body :is(p, figcaption) a:not([class])").evaluateAll((elements) => elements
      .map((link) => ({ text: link.textContent.trim(), line: getComputedStyle(link).textDecorationLine })));
    assert.ok(links.length > 0, `${path} has no article links to check`);
    assert.deepEqual(links.filter(({ line }) => !line.includes("underline")), [], path);
  }
  await context.close();
});

test("header toggles show a focus ring to keyboard users", async () => {
  const { context, page } = await openPage();
  for (const selector of [".theme-toggle", ".lang-switch-toggle"]) {
    await page.goto(base);
    const control = page.locator(`${selector}:visible`).first();
    let reached = false;
    for (let step = 0; step < 60 && !reached; step += 1) {
      await page.keyboard.press("Tab");
      reached = await control.evaluate((element) => element === document.activeElement);
    }
    assert.ok(reached, `${selector} is not reachable with Tab`);
    const ring = await control.evaluate((element) => {
      const style = getComputedStyle(element);
      return { style: style.outlineStyle, width: Number.parseFloat(style.outlineWidth) };
    });
    assert.notEqual(ring.style, "none", selector);
    assert.ok(ring.width >= 2, `${selector} outline is ${ring.width}px`);
  }
  await context.close();
});

test("an area that scrolls sideways can be reached and named", async () => {
  const { context, page } = await openPage({ viewport: { width: 320, height: 800 } });
  await page.goto(`${base}/projects/bpmn-for-mermaid/`, { waitUntil: "load" });
  const areas = () => page.locator("main pre").evaluateAll((elements) => elements
    .filter((element) => element.scrollWidth > element.clientWidth + 1 && element.clientWidth > 0)
    .map((element) => ({ tab: element.tabIndex, name: element.getAttribute("aria-label") })));
  await page.waitForFunction(() => document.querySelector('main pre[tabindex="0"]'));
  const found = await areas();
  assert.ok(found.length > 0, "fixture page no longer has a wide code sample");
  for (const area of found) {
    assert.equal(area.tab, 0);
    assert.match(area.name, /code sample.*, scrollable$/);
  }
  assert.equal(new Set(found.map((area) => area.name)).size, found.length, "names repeat");
  await page.goto(`${base}/universe/`, { waitUntil: "load" });
  await page.waitForTimeout(500);
  assert.equal(await page.locator(".universe-diagram[data-scroll-stop]").count(), 0);
  await context.close();
});

const DEMOS = [
  "/projects/mermaid-theme-builder/", "/projects/abrahamic-reference-engine/",
  "/projects/glee-fully-chai-chasers/", "/projects/found-ry/",
  "/projects/bpmn-for-mermaid/", "/skillz-forge/", "/skillz-forge/skillz-shield/",
];

// The BPMN playground sits close enough to the top to load straight away.
const FAR_DEMOS = new Set(DEMOS.filter((path) => path !== "/projects/bpmn-for-mermaid/"));

test("a slow live demo offers its link, then gets out of the way", async () => {
  await Promise.all(DEMOS.map(async (path) => {
    const { context, page } = await openPage();
    const pending = [];
    await context.route((url) => url.origin !== base, (route) => (
      route.request().resourceType() === "document" ? pending.push(route) : route.abort()
    ));
    await page.clock.install();
    await page.goto(`${base}${path}`, { waitUntil: "domcontentloaded" });
    const overlay = page.locator(".iframe-loading-overlay").first();
    const link = overlay.locator("a");
    assert.equal(await overlay.getAttribute("aria-hidden"), null, `${path} hides its status`);
    assert.equal(await overlay.getAttribute("role"), "status", `${path} does not announce its status`);
    await page.clock.runFor(9000);
    if (FAR_DEMOS.has(path)) assert.equal(await link.isVisible(), false, `${path} timer ran before the demo was near`);
    await overlay.scrollIntoViewIfNeeded();
    await page.waitForTimeout(300);
    await page.clock.runFor(9000);
    await link.waitFor({ state: "visible", timeout: 5000 });
    await link.focus();
    assert.ok(await link.evaluate((element) => element === document.activeElement), `${path} link takes focus`);
    assert.ok(pending.length > 0, `${path} never requested its demo`);
    await Promise.all(pending.map((route) => route.fulfill({ contentType: "text/html", body: "<p>Ready</p>" })));
    await page.waitForFunction(() => (
      document.querySelector(".iframe-loading-overlay").classList.contains("loaded")
    ));
    await page.clock.runFor(1000);
    await link.waitFor({ state: "hidden", timeout: 5000 });
    await page.waitForFunction(() => (
      getComputedStyle(document.querySelector(".iframe-loading-overlay")).visibility === "hidden"
    ), null, { timeout: 5000 });
    assert.ok(await page.evaluate(() => document.activeElement !== document.body), `${path} drops focus`);
    await context.close();
  }));
});

test("glossary links land on a term list", () => {
  const read = (path) => readFileSync(new URL(`../${path}`, import.meta.url), "utf8");
  const forge = read("prompt-forge/index.html");
  assert.match(forge, /id="plain-terms"/);
  for (const path of ["projects/bpmn-for-mermaid", "projects/mermaid-theme-builder",
    "projects/found-ry", "projects/mac-studio-local-ai-workbench", "skillz-forge"]) {
    assert.match(read(`${path}/index.html`), /href="\/prompt-forge\/#plain-terms"/, path);
  }
});

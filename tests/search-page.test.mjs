import assert from "node:assert/strict";
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { after, before, test } from "node:test";
import { dirname, extname, resolve } from "node:path";
import { chromium } from "playwright";

const testsDirectory = dirname(fileURLToPath(import.meta.url));
const repositoryRoot = resolve(testsDirectory, "..");
let server;
let baseUrl;

// Search interactions begin after the first-visit announcement is dismissed.
// The announcement's own focus and persistence have dedicated regressions.
async function dismissAnnouncement(page) {
  await page.waitForLoadState('load');
  const announcement = page.locator('#capability-transition-dialog[open]');
  if (await announcement.count()) {
    await page.getByRole('button', { name: 'Close transition announcement' }).click();
    await page.waitForFunction(() => !document.getElementById('capability-transition-dialog').open);
  }
}


function contentTypeFor(pathname) {
  const ext = extname(pathname).toLowerCase();
  return { ".css": "text/css; charset=utf-8", ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".json": "application/json; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".webp": "image/webp" }[ext] || "text/plain; charset=utf-8";
}

async function serveFile(request, response) {
  const url = new URL(request.url, "http://search-test");
  let pathname = url.pathname;
  if (pathname.endsWith("/")) pathname += "index.html";
  const filePath = resolve(repositoryRoot, "." + pathname);
  if (!filePath.startsWith(repositoryRoot)) { response.writeHead(403); response.end("forbidden"); return; }
  try { const body = await readFile(filePath); response.writeHead(200, { "content-type": contentTypeFor(filePath) }); response.end(body); }
  catch { response.writeHead(404, { "content-type": "text/plain; charset=utf-8" }); response.end("missing"); }
}

before(async () => {
  server = createServer((request, response) => serveFile(request, response).catch((error) => { response.writeHead(500); response.end(error.message); }));
  await new Promise((resolveListen) => server.listen(0, "127.0.0.1", resolveListen));
  baseUrl = `http://127.0.0.1:${server.address().port}`;
});
after(async () => { await new Promise((resolveClose, rejectClose) => server.close((error) => error ? rejectClose(error) : resolveClose())); });

test("AskJamie Search returns to the menu item and leaves the next Escape to navigation", async () => {
  const browser = await chromium.launch();
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const press = key => page.keyboard.press(key);
    const resize = width => page.setViewportSize({ width, height: 900 });
    const open = async (key = "/") => {
      await press(key);
      await page.locator(".okh-search-input:focus").waitFor({ timeout: 3000 });
    };
    const focus = async selector => {
      assert.equal(await page.locator(".okh-search-overlay[data-open=true]").count(), 0);
      assert.ok(await page.locator(selector + ":focus").isVisible(), selector);
    };
    await page.route("**/menu-fixture/", route => route.fulfill({
      contentType: "text/html",
      body: `<!doctype html><style>
        .has-submenu:not(:focus-within) .submenu { display: none }
        @media (min-width: 769px) { .nav-toggle { display: none } }
        @media (max-width: 768px) {
          header:not(.nav-open) nav { display: none }
          .has-submenu .submenu { display: block !important }
        }
        .okh-search-overlay[data-open=false] { display: none }
      </style><script defer src="/assets/js/app.js"></script>
      <body class="askjamie-main"><header class="site-header"><div class="container">
        <nav id="navigation"><div class="has-submenu">
          <a href="/about/">About</a><div class="submenu">
            <a href="/contact/">Contact</a><a href="/legal/">Legal</a>
          </div>
        </div></nav><button class="nav-toggle" aria-controls="navigation">Menu</button>
      </div></header></body>`,
    }));
    await page.goto(baseUrl + "/menu-fixture/");
    const about = page.locator('a[href="/about/"]');
    const contact = 'a[href="/contact/"]';
    await about.focus();
    await press("Tab");
    await focus(contact);
    await open("ControlOrMeta+k");
    await press("Escape");
    await focus(contact);
    await press("Tab");
    await focus('a[href="/legal/"]');

    await resize(768);
    await page.locator("#navigation[inert]").waitFor({ state: "attached" });
    await page.locator(".nav-toggle").press("Enter");
    await page.locator("#navigation a:focus").waitFor();
    await press("Tab");
    await focus(contact);
    await open();
    await press("Escape");
    await focus(contact);
    assert.equal(await page.locator(".nav-toggle").getAttribute("aria-expanded"), "true");
    await press("Escape");
    await focus('.nav-toggle[aria-expanded="false"]');
    assert.equal(await page.locator("#navigation[inert]").count(), 1);

    await open();
    await resize(769);
    await page.locator("#navigation:not([inert])").waitFor();
    await press("Escape");
    await focus(".okh-search-trigger");
    await about.focus();
    await open();
    await resize(768);
    await page.locator("#navigation[inert]").waitFor({ state: "attached" });
    await page.locator(".okh-search-close").click();
    await focus(".nav-toggle");

    await resize(1280);
    await page.locator("#navigation:not([inert])").waitFor();
    for (const attribute of ["hidden", "inert", "aria-hidden"]) {
      await about.focus();
      await press("Tab");
      await focus(contact);
      await open();
      await page.locator(contact).evaluate((link, name) => link.setAttribute(name, "true"), attribute);
      await press("Escape");
      await focus(".okh-search-trigger");
      await page.locator(contact).evaluate((link, name) => link.removeAttribute(name), attribute);
    }
  } finally {
    await browser.close();
  }
});

test("the transition dialog restores a usable opener or falls back to the skip link", async () => {
  const browser = await chromium.launch();
  try {
    for (const disabled of [false, true]) {
      const page = await browser.newPage();
      await page.route("**/transition-fixture/", route => route.fulfill({
        contentType: "text/html",
        body: `<!doctype html><a class="okh-skip-link" href="#main">Skip</a>
          <button id="opener">Details</button><main id="main"></main>
          <dialog id="capability-transition-dialog"><button data-close-transition>Close</button></dialog>`,
      }));
      await page.goto(baseUrl + "/transition-fixture/");
      await page.locator("#opener").focus();
      await page.addScriptTag({ url: baseUrl + "/assets/js/app.js" });
      await page.locator("dialog[open]").waitFor();
      if (disabled) await page.locator("#opener").evaluate(button => { button.disabled = true; });
      await page.locator("[data-close-transition]").click();
      // Native dialog dismissal can restore focus before the close handler runs.
      await page.waitForFunction(() => sessionStorage.getItem("okh-capability-transition-2026-09-29") === "dismissed");
      await page.locator(disabled ? ".okh-skip-link:focus" : "#opener:focus").waitFor({ timeout: 3000 });
      await page.close();
    }
  } finally {
    await browser.close();
  }
});

function makeSearchEntries() {
  const entries = [];
  for (let i = 1; i <= 60; i += 1) entries.push({ url: `/brand-${String(i).padStart(2, "0")}/`, title: `Brand ${i}`, category: "Brand", description: `omega brand ${i}`, headings: [], body: `omega brand ${i}` });
  entries.push({ url: "/project-61/", title: "Project 61", category: "Project", description: "omega project 61", headings: [], body: "omega project 61" });
  for (let i = 62; i <= 80; i += 1) entries.push({ url: `/project-${i}/`, title: `Project ${i}`, category: "Project", description: `omega project ${i}`, headings: [], body: `omega project ${i}` });
  return entries;
}

test("search requests only the brand's catalog and announces English fallback", async (t) => {
  const browser = await chromium.launch();
  const english = "/assets/data/search-index.json";
  const french = "/assets/data/search-index.fr.json";
  const version = "a12bc345";
  try {
    for (const [brand, lang, metadata, expected, fallback] of [
      ["", "fr-FR", version, french, false],
      ["", "en", version, english, false],
      ["", "de-DE", null, english, true],
      ["askjamie-main", "fr-CA", version, english, true],
      ["askjamie-main", "es-MX", null, english, true],
      ["askjamie-main", "en-GB", version, english, false],
      ["glee-main", "fr-CA", version, french, false],
      ["glee-main", "en-US", version, english + "?v=" + version, false],
      ["glee-main", "es-ES", version, english + "?v=" + version, true],
      ["glee-main", "en", null, english, false],
      ["glee-main", "en", "A12BC345", english, false],
      ["glee-main", "en", "a12bc345&amp;extra=1", english, false],
    ]) {
      await t.test(`${brand || "Forge"} ${lang} with ${metadata ?? "no version"}`, async () => {
        const page = await browser.newPage();
        try {
          const requests = [];
          const meta = metadata === null ? "" : `<meta name="search-index-version" content="${metadata}">`;
          await page.route("**/catalog-fixture/**", route => route.fulfill({
            contentType: "text/html",
            body: `<!doctype html><html lang="${lang}"><head>${meta}
              <script defer src="/assets/js/app.js"></script></head>
              <body class="${brand}"><main><input id="search-page-input">
              <p role="status" id="search-stats"></p><div id="search-results"></div></main></body></html>`,
          }));
          await page.route("**/assets/data/search-index*", route => {
            requests.push(route.request().url());
            return route.fulfill({ json: { entries: [{ url: "/brand-01/", title: "Omega", category: "Brand" }] } });
          });
          await page.goto(baseUrl + "/catalog-fixture/?q=omega");
          await page.locator('#search-results a[href="/brand-01/"]').waitFor({ timeout: 5000 });
          assert.deepEqual(requests, [baseUrl + expected]);
          const status = await page.getByRole("main").getByRole("status").innerText();
          assert.equal(status.includes("Search English content."), fallback);
        } finally {
          await page.close();
        }
      });
    }
  } finally {
    await browser.close();
  }
});

for (const overlayMode of [true, false]) {
  test(`search leaves composing and modified input keys to the browser (${overlayMode ? "overlay" : "page"})`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage();
    try {
      await page.goto(`${baseUrl}${overlayMode ? "/prompt-forge/" : "/search/"}`);
      await dismissAnnouncement(page);
      if (overlayMode) await page.locator(".okh-search-trigger").click();
      const input = page.locator(overlayMode ? ".okh-search-input" : "#search-page-input");
      const results = page.locator(overlayMode ? ".okh-search-results" : "#search-results");
      await input.fill("FoundRy");
      await results.locator('.okh-search-result[href="/projects/found-ry/"]').waitFor();
      const searchUrl = page.url();
      for (const options of [
        { key: "ArrowDown", isComposing: true },
        { key: "ArrowUp", keyCode: 229 },
        { key: "ArrowDown", ctrlKey: true },
        { key: "ArrowDown", metaKey: true },
        { key: "ArrowDown", altKey: true },
        { key: "ArrowDown", shiftKey: true },
        { key: "Enter", isComposing: true },
      ]) {
        await input.focus();
        const state = await input.evaluate((element, options) => {
          const event = new KeyboardEvent("keydown", { bubbles: true, cancelable: true, ...options });
          element.dispatchEvent(event);
          return { prevented: event.defaultPrevented, inputFocused: document.activeElement === element };
        }, options);
        assert.deepEqual(state, { prevented: false, inputFocused: true }, JSON.stringify(options));
        assert.equal(page.url(), searchUrl);
      }
      await input.press("ArrowDown");
      assert.equal(await results.locator('.okh-search-result:focus').count(), 1);
      await page.keyboard.press("Enter");
      await page.waitForURL(`${baseUrl}/projects/found-ry/`);
    } finally { await browser.close(); }
  });
}

for (const width of [1280, 320]) {
  for (const overlayMode of [true, false]) {
    test(`FoundRy joined name finds its published project (${width}px, ${overlayMode ? "overlay" : "page"})`, async () => {
      const browser = await chromium.launch({ headless: true });
      const page = await browser.newPage({ viewport: { width, height: 900 } });
      try {
        await page.goto(`${baseUrl}${overlayMode ? "/prompt-forge/" : "/search/"}`);
        await dismissAnnouncement(page);
        if (overlayMode) await page.locator(".okh-search-trigger").click();
        const input = page.locator(overlayMode ? ".okh-search-input" : "#search-page-input");
        const results = page.locator(overlayMode ? ".okh-search-results" : "#search-results");
        const first = results.locator(".okh-search-result").first();
        for (const query of ["FoundRy", "FOUNDRY", "found-ry", "Found‑Rᵧ"]) {
          await input.fill(query);
          await page.waitForFunction(({ selector, query }) => document.querySelector(selector).textContent.includes(query), { selector: overlayMode ? ".okh-search-status" : "#search-stats", query });
          const href = await first.getAttribute("href");
          if (query === "Found‑Rᵧ") assert(href.startsWith("/projects/found-ry/"), query);
          else assert.equal(href, "/projects/found-ry/", query);
          assert.match(await first.textContent(), /Found‑Rᵧ/);
        }
        await input.fill("FoundRy");
        await page.waitForFunction(selector => document.querySelector(selector).textContent.includes("FoundRy"), overlayMode ? ".okh-search-status" : "#search-stats");
        await first.click();
        await page.waitForURL(`${baseUrl}/projects/found-ry/`);
        assert.match(await page.locator("h1").textContent(), /Found/);
        assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      } finally { await browser.close(); }
    });
  }
}

for (const overlayMode of [true, false]) {
  test(`joined route names exclude fragments and partial names (${overlayMode ? "overlay" : "page"})`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage();
    try {
      const entries = [
        { url: "/unrelated/#found-ry", title: "Unrelated anchor" },
        { url: "/other/?found-ry", title: "Unrelated query" },
        { url: "/projects/found-ry-extra/", title: "Longer name" },
        { url: "/projects/found-ry/", title: "Found‑Rᵧ" },
      ];
      await page.route("**/assets/data/search-index.json", route => route.fulfill({ contentType: "application/json", body: JSON.stringify({ entries }) }));
      await page.goto(`${baseUrl}${overlayMode ? "/prompt-forge/" : "/search/"}`);
      await dismissAnnouncement(page);
      if (overlayMode) await page.locator(".okh-search-trigger").click();
      await page.locator(overlayMode ? ".okh-search-input" : "#search-page-input").fill("FoundRy");
      const links = page.locator(overlayMode ? ".okh-search-results .okh-search-result" : "#search-results .okh-search-result");
      await links.first().waitFor();
      assert.equal(await links.count(), 1);
      assert.equal(await links.first().getAttribute("href"), "/projects/found-ry/");
    } finally { await browser.close(); }
  });

  test(`search distinguishes loading and an empty index (${overlayMode ? "overlay" : "page"})`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage();
    let releaseIndex;
    const pending = new Promise(resolve => { releaseIndex = resolve; });
    try {
      await page.route("**/assets/data/search-index.json", async route => {
        await pending;
        await route.fulfill({ contentType: "application/json", body: '{"entries":[]}' });
      });
      await page.goto(`${baseUrl}${overlayMode ? "/" : "/search/"}`, { waitUntil: "domcontentloaded" });
      await dismissAnnouncement(page);
      if (overlayMode) await page.locator(".okh-search-trigger").click();
      const input = page.locator(overlayMode ? ".okh-search-input" : "#search-page-input");
      const status = page.locator(overlayMode ? ".okh-search-status" : "#search-stats");
      await input.fill("omega");
      assert.match(await status.textContent(), /Loading/);
      releaseIndex();
      await page.waitForFunction(selector => document.querySelector(selector).textContent.includes("No indexed pages"), overlayMode ? ".okh-search-status" : "#search-stats");
      await input.fill("");
      assert.match(await status.textContent(), /No indexed pages/);
      await input.press("Enter");
      assert.equal(await input.evaluate(el => el === document.activeElement), true);
    } finally { releaseIndex(); await browser.close(); }
  });

  test(`search focuses ordinary result links (${overlayMode ? "overlay" : "page"})`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage();
    try {
      await page.route("**/assets/data/search-index.json", route => route.fulfill({
        contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries().slice(0, 3) }),
      }));
      await page.goto(`${baseUrl}${overlayMode ? "/" : "/search/?q=omega"}`, { waitUntil: "networkidle" });
      await dismissAnnouncement(page);
      const trigger = page.locator(".okh-search-trigger");
      if (overlayMode) await trigger.click();
      const input = page.locator(overlayMode ? ".okh-search-input" : "#search-page-input");
      const scope = page.locator(overlayMode ? ".okh-search-results" : "#search-results");
      await input.fill("omega");
      const links = scope.locator(".okh-search-result");
      await links.first().waitFor();
      await input.press("ArrowDown");
      assert.equal(await links.first().evaluate(el => el === document.activeElement), true);
      await page.keyboard.press("ArrowDown");
      assert.equal(await links.nth(1).evaluate(el => el === document.activeElement), true);
      await page.keyboard.press("Tab");
      assert.equal(await links.last().evaluate(el => el === document.activeElement), true);
      await page.keyboard.press("ArrowDown");
      assert.equal(await links.last().evaluate(el => el === document.activeElement), true);
      await page.keyboard.press("ArrowUp");
      await page.keyboard.press("ArrowUp");
      await page.keyboard.press("ArrowUp");
      assert.equal(await input.evaluate(el => el === document.activeElement), true);
      assert.equal(await input.inputValue(), "omega");
      await input.press("ArrowUp");
      assert.equal(await links.last().evaluate(el => el === document.activeElement), true);
      await input.focus();
      await input.fill("no-such-result");
      await input.press("ArrowDown");
      assert.equal(await input.evaluate(el => el === document.activeElement), true);
      await input.fill("omega");
      if (overlayMode) {
        await input.press("ArrowDown");
        await page.keyboard.press("Escape");
        assert.equal(await trigger.evaluate(el => el === document.activeElement), true);
        await trigger.click();
      }
      await input.press("ArrowDown");
      const target = await links.first().getAttribute("href");
      await page.keyboard.press("Enter");
      await page.waitForURL(`${baseUrl}${target}`);
    } finally { await browser.close(); }
  });
}

test("320px empty search keeps its query through keyboard full-search recovery", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  const absentQuery = "missing & route?";
  try {
    await page.route("**/assets/data/search-index.json", route => route.fulfill({
      contentType: "application/json",
      body: JSON.stringify({ entries: [
        { url: "/projects/found-ry/", title: "FoundRy", category: "Project", description: "recovery fixture", headings: [], body: "recovery fixture" },
        { url: "/writings/murderbird/", title: "The MurderBird", category: "Writing", description: "recovery fixture", headings: [], body: "recovery fixture" },
      ] }),
    }));
    await page.goto(`${baseUrl}/writings/`);
    await dismissAnnouncement(page);
    await page.locator(".okh-search-trigger").press("Enter");
    const overlay = page.getByRole("dialog", { name: "Search OverKill Hill", exact: true });
    await overlay.waitFor({ state: "visible" });
    const input = overlay.locator(".okh-search-input");
    await page.waitForFunction(() => document.activeElement?.matches(".okh-search-input"));
    await input.fill(absentQuery);
    await page.waitForFunction(() => document.querySelector(".okh-search-status").textContent.includes("No search results"));
    assert.equal(await overlay.locator(".okh-search-result").count(), 0);

    await input.press("Tab");
    assert.equal(await overlay.getByRole("button", { name: "Close search", exact: true }).evaluate(el => el === document.activeElement), true);
    await page.keyboard.press("Tab");
    const fullSearch = overlay.getByRole("link", { name: "Open full search →", exact: true });
    assert.equal(await fullSearch.evaluate(el => el === document.activeElement), true);
    await page.keyboard.press("Enter");
    await page.waitForURL(url => url.pathname === "/search/" && url.searchParams.get("q") === absentQuery);
    const pageInput = page.locator("#search-page-input");
    assert.equal(await pageInput.inputValue(), absentQuery);
    assert.equal(await pageInput.evaluate(el => el === document.activeElement), true);
    await page.waitForFunction(() => document.querySelector("#search-stats").textContent.includes("0 results"));

    await pageInput.fill("recovery");
    await page.waitForFunction(() => document.querySelectorAll("#search-results .okh-search-result").length === 2);
    assert.equal(new URL(page.url()).searchParams.get("q"), "recovery");
    assert.equal(await pageInput.evaluate(el => el === document.activeElement), true);
    assert(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
});

test("overlay keyboard selection survives the delayed opener focus after reopening", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  try {
    await page.clock.install();
    await page.route("**/assets/data/search-index.json", route => route.fulfill({
      contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries().slice(0, 3) }),
    }));
    await page.goto(`${baseUrl}/`, { waitUntil: "domcontentloaded" });
    await dismissAnnouncement(page);

    const trigger = page.locator(".okh-search-trigger");
    const overlay = page.locator(".okh-search-overlay");
    const input = overlay.locator(".okh-search-input");
    await trigger.click();
    await input.fill("omega");
    const first = overlay.locator(".okh-search-result").first();
    await first.waitFor();
    await page.clock.fastForward(31);

    await page.keyboard.press("Escape");
    await overlay.waitFor({ state: "hidden" });
    await trigger.click();
    await overlay.waitFor({ state: "visible" });
    await input.press("ArrowDown");
    await page.clock.fastForward(31);

    const navigationState = await page.evaluate(() => {
      const active = document.activeElement;
      const marked = document.querySelector('.okh-search-result[data-active="true"]');
      return {
        focusedHref: active?.matches(".okh-search-result") ? active.getAttribute("href") : null,
        markedHref: marked?.getAttribute("href") || null,
      };
    });
    assert.deepEqual(navigationState, {
      focusedHref: "/brand-01/",
      markedHref: "/brand-01/",
    });

    await page.keyboard.press("Enter");
    await page.waitForURL(`${baseUrl}/brand-01/`);
  } finally {
    await browser.close();
  }
});

test("Enter from the dedicated search input opens its first result", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  try {
    await openSearchPage(page, route => route.fulfill({ contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) }));
    const target = await page.locator("#search-results .okh-search-result").first().getAttribute("href");
    await page.locator("#search-page-input").press("Enter");
    await page.waitForURL(`${baseUrl}${target}`);
  } finally { await browser.close(); }
});

test("uses each site's identity and vocabulary in the shared search overlay", async () => {
  const browser = await chromium.launch({ headless: true });
  const home = await readFile(resolve(repositoryRoot, "index.html"), "utf8");
  const brands = [
    { bodyClass: "", label: "Search OverKill Hill", hint: "mermaid", introduction: /writings, projects, manifesto/ },
    { bodyClass: "glee-main", label: "Search Glee‑fully Tools", hint: "budget", introduction: /Glee‑fully Toolbox/ },
    { bodyClass: "askjamie-main", label: "Search AskJamie", hint: "clarity", introduction: /across AskJamie/ },
  ];
  try {
    for (const brand of brands) {
      const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
      try {
        // Set the brand before deferred shared code runs. Retain the real shell
        // and CSP; optional sibling modules are outside this copy regression.
        await page.route(`${baseUrl}/`, route => route.fulfill({
          contentType: "text/html", body: home.replace(/<body\b[^>]*>/i, `<body class="${brand.bodyClass}">`),
        }));
        await page.route(/\/assets\/js\/(?:glee-site-enhancements|askjamie-analytics)\.js(?:\?.*)?$/, route => route.fulfill({ contentType: "text/javascript", body: "export {};" }));
        await page.route("**/assets/data/search-index.json", route => route.fulfill({ contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) }));
        await page.goto(`${baseUrl}/`, { waitUntil: "domcontentloaded" });
        await dismissAnnouncement(page);
        await page.locator(".okh-search-trigger").click();
        const overlay = page.getByRole("dialog", { name: brand.label, exact: true });
        await overlay.waitFor({ state: "visible" });
        await overlay.getByRole("button", { name: brand.hint, exact: true }).waitFor();
        assert.match(await overlay.locator(".okh-search-empty").innerText(), brand.introduction);
        if (brand.bodyClass) assert.doesNotMatch(await overlay.innerText(), /Search across writings|Council archives/);
      } finally { await page.close(); }
    }
  } finally { await browser.close(); }
});

test("returning to the Search field restores the first result only on AskJamie", async (t) => {
  const browser = await chromium.launch();
  try {
    for (const brand of ["askjamie-main", "glee-main", ""]) {
      for (const overlay of [false, true]) {
        await t.test(`${brand || "OverKill Hill"} ${overlay ? "overlay" : "page"}`, async () => {
          const page = await browser.newPage();
          try {
            await page.route(`${baseUrl}/refocus/`, route => route.fulfill({
              contentType: "text/html",
              body: `<!doctype html><body class="${brand}"><header class="site-header"><div class="container"></div></header>
                <main><input id="search-page-input" type="search"><div id="search-results"></div></main>
                <script defer src="/assets/js/app.js"></script></body>`,
            }));
            await page.route(/\/assets\/js\/(?:glee-site-enhancements|askjamie-analytics)\.js$/, route =>
              route.fulfill({ contentType: "text/javascript", body: "export {};" }));
            await page.route("**/assets/data/search-index.json", route =>
              route.fulfill({ json: { entries: makeSearchEntries().slice(0, 3) } }));
            await page.route("**/brand-*/", route => route.fulfill({ contentType: "text/html", body: "Result" }));
            await page.goto(`${baseUrl}/refocus/`);
            if (overlay) await page.keyboard.press("ControlOrMeta+k");
            const field = page.locator(overlay ? ".okh-search-input" : "#search-page-input");
            const results = page.locator(overlay ? ".okh-search-results a" : "#search-results a");
            await field.fill("omega");
            await results.nth(2).waitFor({ timeout: 3000 });
            const destinations = () => results.evaluateAll(links => links.map(link => link.href));
            const original = await destinations();
            assert.equal(new Set(original).size, 3);
            const checkResult = async index => {
              assert.ok(await results.evaluateAll((links, i) => links[i].matches(":focus-visible") &&
                links.every((link, j) => (link.dataset.active === "true") === (i === j)), index));
            };
            await field.press("ArrowDown");
            await checkResult(0);
            await page.keyboard.press("ArrowUp");
            assert.ok(await field.evaluate(input => input.matches(":focus")));
            await page.keyboard.press("ArrowDown");
            await page.keyboard.press("ArrowDown");
            await checkResult(1);
            await field.focus();
            assert.equal(await field.inputValue(), "omega");
            assert.ok(await field.evaluate(input => input.matches(":focus")));
            const expected = brand === "askjamie-main" ? 0 : 1;
            const target = original[expected];
            assert.deepEqual(await destinations(), original);
            assert.deepEqual(await results.evaluateAll(links =>
              links.filter(link => link.dataset.active === "true").map(link => link.href)), [target]);
            await page.keyboard.press("Enter");
            await page.waitForURL(target, { timeout: 3000 });
          } finally { await page.close(); }
        });
      }
    }
  } finally { await browser.close(); }
});

test("AskJamie search preserves input, filters and focus during startup", async (t) => {
  const browser = await chromium.launch();
  try {
    for (const action of ["type", "filter", "link", "dialog", "history"]) {
      await t.test(action, async () => {
        const page = await browser.newPage();
        const field = page.locator("#search-page-input");
        const link = page.locator("#updates");
        const overlay = page.locator(".okh-search-input");
        const held = action === "type" ? "/assets/js/app.js" : "/assets/data/search-index.json";
        let release;
        const pending = new Promise(resolve => { release = resolve; });
        try {
          await page.route("**/ask-search/**", route => route.fulfill({
            contentType: "text/html",
            body: `<!doctype html><html lang="en"><body class="askjamie-main">
              <a id="updates" href="/whats-next/">Updates</a>
              <main><input id="search-page-input" type="search">
              <div id="search-categories"></div><div id="search-results"></div></main>
              <script defer src="/assets/js/app.js"></script></body></html>`,
          }));
          await page.route("**/assets/js/askjamie-analytics.js", route =>
            route.fulfill({ contentType: "text/javascript", body: "export {};" }));
          await page.route("**/assets/**", async route => {
            const path = new URL(route.request().url()).pathname;
            if (path === held) await pending;
            if (path !== "/assets/data/search-index.json") return route.fallback();
            await route.fulfill({ json: { entries: [
              { url: "/lens/", title: "Lens", category: "Lens System" },
              { url: "/other/", title: "Lens notes", category: "Article" },
            ] } });
          });
          const url = new URL("/ask-search/", baseUrl);
          if (action === "filter" || action === "history") url.searchParams.set("cat", "Lens System");
          const requested = page.waitForRequest(r => new URL(r.url()).pathname === held);
          await Promise.all([requested, page.goto(url.href, { waitUntil: "commit" })]);
          if (action === "link" || action === "dialog") {
            await link.focus();
            if (action === "dialog") {
              await page.keyboard.press("ControlOrMeta+k");
              await page.locator(".okh-search-input:focus").waitFor();
            }
          } else {
            await field.fill("Lens");
            if (action === "history") await page.goBack();
          }
          release();
          await page.locator("#search-categories button").first().waitFor({ state: "attached" });
          if (action === "dialog") {
            await page.keyboard.type("Lens");
            assert.equal(await overlay.inputValue(), "Lens");
            assert.equal(await field.inputValue(), "");
            assert.equal(new URL(page.url()).searchParams.has("q"), false);
            await page.keyboard.press("Escape");
          }
          if (action === "link" || action === "dialog") {
            assert.equal(await link.evaluate(el => el.matches(":focus")), true);
          } else {
            assert.equal(await field.inputValue(), action === "history" ? "" : "Lens");
            if (action !== "type") {
              assert.equal(new URL(page.url()).searchParams.get("cat"), "Lens System");
              assert.equal(await page.locator('[data-cat="Lens System"]').getAttribute("aria-pressed"), "true");
            }
            const results = page.locator("#search-results a");
            if (action === "history") {
              assert.equal(new URL(page.url()).searchParams.has("q"), false);
              assert.equal(await results.count(), 0);
              await page.goForward();
              assert.equal(await field.inputValue(), "Lens");
              assert.equal(new URL(page.url()).searchParams.get("cat"), "Lens System");
            }
            assert.equal(new URL(page.url()).searchParams.get("q"), "Lens");
            assert.equal(await results.count(), action === "type" ? 2 : 1);
            if (action !== "type") assert.equal(await results.getAttribute("href"), "/lens/");
          }
        } finally { release(); await page.close(); }
      });
    }
  } finally { await browser.close(); }
});

async function openSearchPage(page, indexResponder, path = "/search/?q=omega&cat=Project") {
  let requestCount = 0;
  await page.route("**/assets/data/search-index.json", async (route) => { requestCount += 1; await indexResponder(route, requestCount); });
  await page.goto(`${baseUrl}${path}`, { waitUntil: "networkidle" });
  await dismissAnnouncement(page);
  return () => requestCount;
}

test("shows a retry when the search index fails, then recovers on retry", async () => {
  const browser = await chromium.launch({ headless: true }); const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    let firstRequest = true;
    const count = await openSearchPage(page, async (route) => { if (firstRequest) { firstRequest = false; await route.fulfill({ status: 503, contentType: "application/json", body: "{}" }); } else await route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ count: 80, entries: makeSearchEntries() }) }); });
    await assert.match(await page.locator(".okh-search-noresults--error").innerText(), /Search could not load the index/i);
    await page.locator(".okh-search-retry").click(); await page.waitForTimeout(1000);
    assert.equal(count() >= 2, true); await assert.match(await page.locator("#search-results").innerText(), /Project 61/);
  } finally { await browser.close(); }
});

test("320px keyboard retry preserves search state after an index outage", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 } });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    const count = await openSearchPage(page, async (route, attempt) => {
      await route.fulfill(attempt === 1
        ? { status: 503, contentType: "application/json", body: "{}" }
        : { contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) });
    });
    const input = page.locator("#search-page-input");
    const retry = page.getByRole("button", { name: "Retry search index", exact: true });
    await retry.waitFor();
    assert.equal(count(), 1);
    assert.match(await page.locator("#search-stats").innerText(), /failed to load/i);
    await input.focus();
    await page.keyboard.press("Tab");
    assert.equal(await retry.evaluate(el => el === document.activeElement), true);
    await page.keyboard.press("Enter");
    await page.locator('#search-results a[href="/project-61/"]').waitFor();
    assert.equal(count(), 2);
    assert.equal(await input.inputValue(), "omega");
    assert.equal(await input.evaluate(el => el === document.activeElement), true);
    assert.equal(new URL(page.url()).searchParams.get("q"), "omega");
    assert.equal(new URL(page.url()).searchParams.get("cat"), "Project");
    assert.equal(await page.locator('#search-categories [data-cat="Project"]').getAttribute("aria-pressed"), "true");
    assert.equal(await page.locator("#search-results .okh-search-result").count(), 20);
    assert.equal(await retry.count(), 0);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true);
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
});

test("times out a shared stalled index request and both search views recover on retry", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  let retryRequestCount = 0;
  const pageErrors = [];
  page.on("pageerror", (error) => pageErrors.push(error.message));

  try {
    await page.addInitScript((indexPath) => {
      const nativeFetch = window.fetch.bind(window);
      let indexFetchCount = 0;
      window.__searchIndexFetchCount = () => indexFetchCount;
      window.fetch = (input, options = {}) => {
        const requestUrl = typeof input === "string" || input instanceof URL ? input : input.url;
        const url = new URL(requestUrl, window.location.href);
        if (url.pathname !== indexPath) return nativeFetch(input, options);
        indexFetchCount += 1;
        if (indexFetchCount !== 1) return nativeFetch(input, options);
        return new Promise((resolve, reject) => {
          const signal = options.signal;
          if (!signal) return;
          const rejectAborted = () => reject(new DOMException("The operation was aborted.", "AbortError"));
          if (signal.aborted) rejectAborted();
          else signal.addEventListener("abort", rejectAborted, { once: true });
        });
      };
    }, "/assets/data/search-index.json");
    await page.route("**/assets/data/search-index.json", async (route) => {
      retryRequestCount += 1;
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({ entries: makeSearchEntries() }),
      });
    });

    await page.goto(`${baseUrl}/search/?q=omega&cat=Project`, { waitUntil: "domcontentloaded" });
    await dismissAnnouncement(page);
    await page.getByRole("button", { name: "Search" }).click();

    assert.equal(await page.evaluate(() => window.__searchIndexFetchCount()), 1,
      "the overlay should reuse the page's pending index request");
    assert.equal(retryRequestCount, 0);
    await Promise.all([
      page.locator("#search-results .okh-search-noresults--error").waitFor({ timeout: 15_000 }),
      page.locator(".okh-search-overlay .okh-search-noresults--error").waitFor({ timeout: 15_000 }),
    ]);
    assert.equal(await page.locator("#search-stats").getAttribute("role"), "status");
    assert.equal(await page.locator(".okh-search-status").getAttribute("role"), "status");
    assert.match(await page.locator("#search-stats").innerText(), /failed to load/i);
    assert.match(await page.locator(".okh-search-status").innerText(), /failed to load/i);
    assert.equal(await page.evaluate(() => window.__searchIndexFetchCount()), 1,
      "the shared stalled fetch should time out without being duplicated");

    const overlayRetryResponse = page.waitForResponse((response) =>
      response.url().endsWith("/assets/data/search-index.json") && response.status() === 200);
    await page.locator(".okh-search-overlay .okh-search-retry").click();
    await overlayRetryResponse;
    await page.locator(".okh-search-overlay .okh-search-noresults--error").waitFor({ state: "hidden" });
    await page.locator(".okh-search-input").fill("project 61");
    await page.locator(".okh-search-overlay").getByText("Project 61", { exact: true }).waitFor();
    assert.equal(retryRequestCount, 1);
    assert.equal(await page.evaluate(() => window.__searchIndexFetchCount()), 2);

    await page.keyboard.press("Escape");
    await page.locator(".okh-search-overlay").waitFor({ state: "hidden" });
    const pageRetryResponse = page.waitForResponse((response) =>
      response.url().endsWith("/assets/data/search-index.json") && response.status() === 200);
    await page.locator("#search-results .okh-search-retry").click();
    await pageRetryResponse;
    await page.locator("#search-results").getByText("Project 61", { exact: true }).waitFor();
    assert.equal(retryRequestCount, 2);
    assert.equal(await page.evaluate(() => window.__searchIndexFetchCount()), 3);
    assert.deepEqual(pageErrors, []);
  } finally {
    await browser.close();
  }
});

test("filters before the global cap and restores URL state", async () => {
  const browser = await chromium.launch({ headless: true }); const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await openSearchPage(page, async (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ count: 80, entries: makeSearchEntries() }) }));
    await page.getByRole("button", { name: /^Project \(/ }).click(); assert.equal(page.url().includes("cat=Project"), true); await assert.match(await page.locator("#search-results").innerText(), /Project 61/);
    await page.getByRole("button", { name: /^Brand \(/ }).click(); await page.goBack(); assert.equal(page.url().includes("cat=Project"), true);
  } finally { await browser.close(); }
});

test("normalizes an unknown category and restores an empty query", async () => {
  const browser = await chromium.launch({ headless: true }); const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await openSearchPage(page, async (route) => route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) }), "/search/?q=omega&cat=NotARealCategory");
    await assert.equal(await page.locator("#search-page-input").inputValue(), "omega"); await assert.equal(await page.locator('[data-cat="all"]').getAttribute("aria-pressed"), "true");
    await page.evaluate(() => window.history.pushState({}, "", "/search/")); await page.evaluate(() => window.dispatchEvent(new PopStateEvent("popstate"))); await assert.equal(await page.locator("#search-page-input").inputValue(), "");
  } finally { await browser.close(); }
});

test("contains overlay index failures without an unhandled rejection", async () => {
  const browser = await chromium.launch({ headless: true }); const page = await browser.newPage({ viewport: { width: 1280, height: 900 } }); const errors = []; let requests = 0; page.on("pageerror", (error) => errors.push(error.message));
  try {
    await page.route("**/assets/data/search-index.json", async (route) => { requests += 1; await route.fulfill(requests === 1 ? { status: 503, contentType: "application/json", body: "{}" } : { status: 200, contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) }); });
    await page.goto(`${baseUrl}/`, { waitUntil: "networkidle" });
    await dismissAnnouncement(page);
    await page.getByRole("button", { name: "Search" }).click();
    await page.locator(".okh-search-overlay .okh-search-noresults--error").waitFor();
    // Arm the retry response before clicking. The previous document's
    // networkidle state can already be satisfied before this fetch starts.
    const retryResponse = page.waitForResponse((response) =>
      response.url().endsWith("/assets/data/search-index.json") && response.status() === 200);
    await page.locator(".okh-search-overlay .okh-search-retry").click();
    await retryResponse;
    await page.locator(".okh-search-overlay .okh-search-noresults--error").waitFor({ state: "hidden" });
    assert.equal(requests >= 2, true);
    assert.deepEqual(errors, []);
  } finally { await browser.close(); }
});

test("preserves an overlay query entered while the index is loading", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  try {
    await page.route("**/assets/data/search-index.json", async (route) => {
      await new Promise((resolveDelay) => setTimeout(resolveDelay, 500));
      await route.fulfill({
        status: 200,
        contentType: "application/json",
        body: JSON.stringify({
          entries: [{
            url: "/resume-builder/",
            title: "Resume Builder",
            category: "Tool",
            description: "Build a clear resume",
            headings: [],
            body: "resume guidance",
          }],
        }),
      });
    });
    await page.goto(`${baseUrl}/`, { waitUntil: "domcontentloaded" });
    await dismissAnnouncement(page);
    await page.getByRole("button", { name: "Search" }).click();
    await page.locator(".okh-search-input").fill("resume");
    await page.locator('.okh-search-result[href="/resume-builder/"]').waitFor();
    await assert.match(await page.locator(".okh-search-status").innerText(), /1 result found/i);
    await assert.equal(await page.locator(".okh-search-input").inputValue(), "resume");
    await assert.equal(await page.locator('.okh-search-results > [role="listitem"]').count(), 1);
    await assert.equal(await page.getByRole("link", { name: /Resume Builder/ }).getAttribute("href"), "/resume-builder/");
  } finally {
    await browser.close();
  }
});

test("highlights normalized matches in original text and locates snippets after Unicode expansions", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  const title = "P³ résumé cafe\u0301 & <notes>";
  try {
    await openSearchPage(page, route => route.fulfill({ contentType: "application/json", body: JSON.stringify({ entries: [{
      url: "/normalized-example/", title, category: "Project", headings: [],
      body: "ﬃ ".repeat(100) + "anchor résumé marker", description: "Unicode examples",
    }] }) }), "/search/?q=resume");
    const result = page.locator('.okh-search-result[href="/normalized-example/"]');
    assert.equal(await result.locator("h3 mark").innerText(), "résumé");
    assert.match(await result.locator(".okh-search-result-snippet").innerText(), /anchor résumé marker/);
    assert.equal(await result.locator("h3").innerText(), title);
    assert.equal(await result.locator("h3 notes").count(), 0, "Original markup-like content stays text");
    await page.locator("#search-page-input").fill("p3");
    assert.equal(await result.locator("h3 mark").innerText(), "P³");
    await page.locator("#search-page-input").fill("cafe");
    assert.equal(await result.locator("h3 mark").textContent(), "cafe\u0301");
    await page.locator("#search-page-input").fill("resume sum");
    assert.equal(await result.locator("h3 mark").count(), 1, "Overlapping matches merge without nested markup");
    assert.equal(await result.locator("h3 mark").innerText(), "résumé");
  } finally { await browser.close(); }
});

test("Glee's unfiltered catalog omits snippets while searched results retain them", async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage();
  try {
    const html = await readFile(resolve(repositoryRoot, "search/index.html"), "utf8");
    await page.route(`${baseUrl}/search/`, route => route.fulfill({ contentType: "text/html", body: html.replace(/<body\b[^>]*>/i, '<body class="glee-main">') }));
    await page.route(/\/assets\/js\/glee-site-enhancements\.js(?:\?.*)?$/, route => route.fulfill({ contentType: "text/javascript", body: "export {};" }));
    await openSearchPage(page, route => route.fulfill({ contentType: "application/json", body: JSON.stringify({ entries: makeSearchEntries() }) }), "/search/");
    assert.equal(await page.locator("#search-results .okh-search-result").count(), 60);
    assert.equal(await page.locator("#search-results .okh-search-result-snippet").count(), 0);
    await page.locator("#search-page-input").fill("omega");
    assert.equal(await page.locator("#search-results .okh-search-result-snippet").count(), 60);
  } finally { await browser.close(); }
});

test("Glee hero heading contrasts with its actual paper panel in light, dark and automatic modes", async () => {
  const browser = await chromium.launch({ headless: true });
  const css = await readFile(resolve(repositoryRoot, "assets/css/theme.css"), "utf8");
  const luminance = rgb => rgb.match(/\d+/g).slice(0, 3).map(Number).map(v => v / 255).map(v => v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((n, v, i) => n + v * [0.2126, 0.7152, 0.0722][i], 0);
  try {
    for (const [mode, system] of [["light", "light"], ["dark", "light"], ["auto", "dark"]]) {
      const page = await browser.newPage({ colorScheme: system });
      try {
        await page.setContent(`<html data-theme="light"${mode === "auto" ? "" : ` data-color-scheme="${mode}"`}><body class="glee-main"><div class="glee-hero-card"><h1>Glee-fully Tools</h1></div></body></html>`);
        await page.addStyleTag({ content: css });
        const colors = await page.locator(".glee-hero-card").evaluate(card => ({ ink: getComputedStyle(card.querySelector("h1")).color, paper: getComputedStyle(card, "::before").backgroundColor }));
        const values = [luminance(colors.ink), luminance(colors.paper)].sort((a, b) => b - a);
        const ratio = (values[0] + 0.05) / (values[1] + 0.05);
        assert(ratio >= 4.5, `${mode}: ${JSON.stringify(colors)}, contrast ${ratio.toFixed(2)}:1`);
      } finally { await page.close(); }
    }
  } finally { await browser.close(); }
});


async function settleReadingGeometry(page, selector, { requireVisible = false } = {}) {
  let previous;
  let equal = 0;
  for (let attempt = 0; attempt < 100; attempt += 1) {
    await new Promise(resolve => setTimeout(resolve, 50));
    const sample = await page.locator(selector).evaluate((element, checkTarget) => {
      const rect = element.getBoundingClientRect();
      // A long smooth scroll can look stable before it starts. During article
      // setup, count only samples with the destination below the sticky header.
      if (checkTarget) {
        const headerBottom = document.querySelector('header').getBoundingClientRect().bottom;
        if (rect.top < Math.max(0, headerBottom) || rect.top >= innerHeight) return null;
      }
      return { values: [scrollY, rect.top, rect.height, document.documentElement.scrollHeight], fonts: document.fonts.status };
    }, requireVisible);
    equal = sample && sample.fonts !== 'loading' && previous &&
      sample.values.every((value, index) => Math.abs(value - previous[index]) < 0.25) ? equal + 1 : 0;
    if (equal >= 4) return;
    previous = sample?.values;
  }
  assert.fail('Reading geometry did not settle');
}

async function openArticleSection(page, articleHtml) {
  await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
  if (articleHtml) await page.route('**/writings/first-diagram-is-a-liar/', route => route.fulfill({ contentType: 'text/html', body: articleHtml }));
  await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/`, { waitUntil: 'load' });
  await dismissAnnouncement(page);
  await page.locator('a.okh-skip-link[href="#toc-widget"]').focus();
  await page.keyboard.press('Enter');
  await settleReadingGeometry(page, '#toc-widget', { requireVisible: true });
  await page.keyboard.press('Tab');
  await page.keyboard.press('Tab');
  assert.equal(await page.locator(':focus').getAttribute('href'), '#the-cost-of-a-tidy-lie');
  await page.keyboard.press('Enter');
  await settleReadingGeometry(page, '#the-cost-of-a-tidy-lie', { requireVisible: true });
}

async function openHistorySearch(page, query = 'first diagram') {
  await page.keyboard.press('ControlOrMeta+k');
  await page.waitForFunction(() => document.querySelector('.okh-search-overlay').dataset.open === 'true' && document.activeElement.matches('.okh-search-input'));
  await page.locator('.okh-search-input').fill(query);
  await page.locator('.okh-search-result').first().waitFor();
}

async function assertVisibleReadingFocus(page, id) {
  const state = await page.evaluate(() => {
    const active = document.activeElement;
    const rect = active.getBoundingClientRect();
    return { id: active.id, top: rect.top, height: innerHeight, header: document.querySelector('header').getBoundingClientRect().bottom, overflow: Math.max(0, document.documentElement.scrollWidth - innerWidth) };
  });
  assert.equal(state.id, id);
  assert.ok(state.top >= Math.max(0, state.header) && state.top < state.height, JSON.stringify(state));
  assert.equal(state.overflow, 0);
}

// First link after the "cost of a tidy lie" heading. Update it when the article gains an earlier link.
const firstSectionHref = '/manifesto/#diagrams-pay-rent';
for (const dismissal of ['Escape', 'Close button']) {
  test(`search restores a transient article opener after ${dismissal}`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
    try {
      await openArticleSection(page);
      const before = await page.evaluate(() => scrollY);
      await openHistorySearch(page);
      if (dismissal === 'Close button') {
        await page.keyboard.press('Tab');
        assert.equal(await page.locator('.okh-search-close:focus').count(), 1);
        await page.keyboard.press('Enter');
      } else await page.keyboard.press('Escape');
      await page.waitForFunction(() => document.querySelector('.okh-search-overlay').dataset.open === 'false');
      await settleReadingGeometry(page, '#the-cost-of-a-tidy-lie');
      await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
      assert.ok(Math.abs(await page.evaluate(() => scrollY) - before) < 1);
      assert.equal(await page.locator('.okh-search-input').inputValue(), 'first diagram');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
      assert.equal(await page.locator('#the-cost-of-a-tidy-lie').getAttribute('tabindex'), null);
    } finally { await browser.close(); }
  });
}

async function assertHistoryControl(locator, expectedScroll) {
  const focus = await locator.evaluate(control => {
    const style = getComputedStyle(control);
    const ring = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
    const top = control.closest('header') ? 0 : Math.max(0, document.querySelector('header').getBoundingClientRect().bottom);
    const boxes = [...control.getClientRects()];
    const visible = control === document.activeElement && control.matches(':focus-visible') &&
      control.checkVisibility({ opacityProperty: true, visibilityProperty: true }) &&
      parseFloat(style.outlineWidth) > 0 && boxes.length > 0 && boxes.every(box => {
        const hit = document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2);
        return control.contains(hit) && box.top >= top + ring && box.left >= ring &&
          box.right + ring <= innerWidth && box.bottom + ring <= innerHeight;
      });
    return { visible, y: scrollY };
  });
  assert.ok(focus.visible, `Expected visible keyboard focus on ${locator}`);
  assert.ok(Math.abs(focus.y - expectedScroll) < 1, `Unexpected scroll at ${locator}`);
}

test('Back from open search at the article contents restores header keyboard navigation', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 844, height: 430 }, reducedMotion: 'no-preference' });
  try {
    await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
    const article = `${baseUrl}/writings/first-diagram-is-a-liar/`;
    await page.goto(article, { waitUntil: 'load' });
    await dismissAnnouncement(page);
    await page.evaluate(async () => {
      document.documentElement.style.fontSize = '20px';
      await document.fonts.ready;
    });
    await page.locator('a.okh-skip-link[href="#toc-widget"]').focus();
    const start = await page.evaluate(() => scrollY);
    await page.keyboard.press('Enter');
    // The widget's top edge can sit behind the header at this text size.
    const firstLink = '#toc-widget .toc-list > li:first-child > a';
    await settleReadingGeometry(page, firstLink, { requireVisible: true });
    await page.keyboard.press('Tab');
    assert.equal(page.url(), article + '#toc-widget');
    assert.ok(await page.locator(firstLink).evaluate(link => link === document.activeElement));
    assert.ok(await page.evaluate(() => scrollY > innerHeight));
    await openHistorySearch(page);

    // There is no fragment to focus on return. Tab must continue in the header
    // instead of following the offscreen contents list back down the article.
    await page.goBack();
    await settleReadingGeometry(page, 'header');
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    assert.equal(page.url(), article);
    await assertHistoryControl(page.locator('.okh-search-trigger'), start);
    await page.keyboard.press('Tab');
    assert.equal(page.url(), article);
    await assertHistoryControl(page.locator('.theme-toggle'), start);
  } finally { await browser.close(); }
});

test('Back from open search respects a newer article focus choice before Forward', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 350, height: 640 }, reducedMotion: 'reduce' });
  try {
    await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
    const article = `${baseUrl}/writings/first-diagram-is-a-liar/`;
    await page.goto(article, { waitUntil: 'load' });
    await dismissAnnouncement(page);
    await page.evaluate(() => { document.documentElement.style.fontSize = '32px'; });
    await settleReadingGeometry(page, 'header');

    // Keep the shortcut focused while reading farther down the page.
    const skip = page.locator('a.okh-skip-link[href="#toc-widget"]');
    const links = page.locator('.article-jump-nav a');
    await skip.focus();
    await links.first().evaluate(link => scrollBy({ top: link.getBoundingClientRect().top - 48, behavior: 'instant' }));
    await settleReadingGeometry(page, '.article-jump-nav');
    const start = await page.evaluate(() => scrollY);
    assert.ok(start > 0 && await page.locator('header').evaluate(header => header.getBoundingClientRect().bottom < 0));
    assert.ok(await skip.evaluate(link => link === document.activeElement));
    await page.keyboard.press('Enter');
    const first = '#toc-widget .toc-list > li:first-child > a';
    await settleReadingGeometry(page, first, { requireVisible: true });
    await page.keyboard.press('Tab');
    const contents = await page.evaluate(() => scrollY);
    assert.ok(contents > start + 640);
    assert.equal(page.url(), article + '#toc-widget');
    await assertHistoryControl(page.locator(first), contents);
    await openHistorySearch(page);

    // A later history listener chooses a link before Search's deferred focus
    // restoration. The contents list has the same hrefs in a different place.
    await links.first().evaluate(link => {
      window.addEventListener('popstate', () => link.focus({ preventScroll: true }), { once: true });
    });
    await page.goBack();
    await settleReadingGeometry(page, '.article-jump-nav');
    assert.equal(page.url(), article);
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    await assertHistoryControl(links.first(), start);
    await page.keyboard.press('Tab');
    await assertHistoryControl(links.nth(1), start);

    await openHistorySearch(page);
    await page.goForward();
    await settleReadingGeometry(page, first, { requireVisible: true });
    assert.equal(page.url(), article + '#toc-widget');
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    assert.equal(await page.locator('#toc-widget:focus').count(), 1);
    await page.keyboard.press('Tab');
    await assertHistoryControl(page.locator(first), contents);
  } finally { await browser.close(); }
});

test('search dismissal preserves native Back and Forward reading focus', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
  try {
    await openArticleSection(page);
    await openHistorySearch(page);
    await page.goBack();
    await settleReadingGeometry(page, '#toc-widget');
    assert.equal(new URL(page.url()).hash, '#toc-widget');
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    await assertVisibleReadingFocus(page, 'toc-widget');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').getAttribute('href'), '#read-the-story-work-through-the-idea');
    await openHistorySearch(page);
    await page.goForward();
    await settleReadingGeometry(page, '#the-cost-of-a-tidy-lie');
    assert.equal(new URL(page.url()).hash, '#the-cost-of-a-tidy-lie');
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
  } finally { await browser.close(); }
});

for (const [alias, heading, nextHref] of [
  ['roy', 'roy-what-did-the-words-buy', '/manifesto/#words-infrastructure'],
  ['scoring-model', 'how-the-council-experiment-was-run', 'https://github.com/OKHP3/first-diagram-is-a-liar/tree/main/archive/diagramming-shootout'],
  ['council-scoring', 'what-the-two-rounds-actually-reveal', 'https://raw.githubusercontent.com/OKHP3/first-diagram-is-a-liar/main/archive/diagramming-shootout/images/v1/etch-ai-sketch-using-a-council-to-design-at-velocity-copilot-v1.png'],
]) {
  test(`search history continues reading at the visible heading for legacy #${alias}`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
    try {
      await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
      await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/#${alias}`, { waitUntil: 'load' });
      await dismissAnnouncement(page);
      await settleReadingGeometry(page, `#${heading}`);
      const nativeScroll = await page.evaluate(() => scrollY);
      await page.locator('a.okh-skip-link[href="#toc-widget"]').focus();
      await page.keyboard.press('Enter');
      await settleReadingGeometry(page, '#toc-widget');
      await openHistorySearch(page);
      await page.goBack();
      await settleReadingGeometry(page, `#${heading}`);
      assert.equal(new URL(page.url()).hash, `#${alias}`);
      assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
      await assertVisibleReadingFocus(page, heading);
      assert.ok(Math.abs(await page.evaluate(() => scrollY) - nativeScroll) < 2, 'Back retains native alias reading position');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), nextHref);
      // Visit the compatibility URL through native same-document navigation,
      // then exercise Forward independently of the Back restoration above.
      await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/#toc-widget`);
      await settleReadingGeometry(page, '#toc-widget');
      await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/#${alias}`);
      await settleReadingGeometry(page, `#${heading}`);
      await page.goBack();
      await settleReadingGeometry(page, '#toc-widget');
      await openHistorySearch(page);
      await page.goForward();
      await settleReadingGeometry(page, `#${heading}`);
      assert.equal(new URL(page.url()).hash, `#${alias}`);
      assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
      await assertVisibleReadingFocus(page, heading);
      assert.ok(Math.abs(await page.evaluate(() => scrollY) - nativeScroll) < 2, 'Forward retains native alias reading position');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), nextHref);
    } finally { await browser.close(); }
  });
}

test('search history does not reinterpret non-alias hidden content as a sibling focus target', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
  try {
    const article = await readFile(resolve(repositoryRoot, 'writings/first-diagram-is-a-liar/index.html'), 'utf8');
    const marker = '<span aria-hidden="true" id="roy"></span>';
    assert.ok(article.includes(marker));
    const fixture = article.replace(marker, '<span aria-hidden="true" id="roy">Hidden content</span><button id="not-a-fragment-alias">Unrelated control</button>');
    await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
    await page.route('**/writings/first-diagram-is-a-liar/', route => route.fulfill({ contentType: 'text/html', body: fixture }));
    await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/#roy`, { waitUntil: 'load' });
    await dismissAnnouncement(page);
    await settleReadingGeometry(page, '#roy-what-did-the-words-buy');
    await page.locator('a.okh-skip-link[href="#toc-widget"]').focus();
    await page.keyboard.press('Enter');
    await settleReadingGeometry(page, '#toc-widget');
    await openHistorySearch(page);
    await page.goBack();
    await settleReadingGeometry(page, '#roy-what-did-the-words-buy');
    assert.equal(new URL(page.url()).hash, '#roy');
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    assert.equal(await page.locator('.okh-search-trigger:focus').count(), 1);
    assert.equal(await page.locator('#not-a-fragment-alias:focus').count(), 0);
  } finally { await browser.close(); }
});

for (const fragment of ['missing-history-check-target', '%E0%A4%A']) {
  test(`search history restores its visible trigger for unavailable #${fragment}`, async () => {
    const browser = await chromium.launch({ headless: true });
    const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
    try {
      await page.route('**/*', route => new URL(route.request().url()).origin === baseUrl ? route.continue() : route.abort('blockedbyclient'));
      await page.goto(`${baseUrl}/writings/first-diagram-is-a-liar/#${fragment}`, { waitUntil: 'load' });
      await dismissAnnouncement(page);
      // The first fragment has no element; the second cannot be URI-decoded.
      // Neither may leave keyboard focus in the dismissed search overlay.
      await page.locator('a.okh-skip-link[href="#toc-widget"]').focus();
      await page.keyboard.press('Enter');
      await settleReadingGeometry(page, '#toc-widget');
      await openHistorySearch(page);
      await page.goBack();
      await settleReadingGeometry(page, 'header');
      assert.equal(new URL(page.url()).hash, `#${fragment}`);
      assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
      assert.equal(await page.locator('.okh-search-trigger:focus').count(), 1);
      assert.equal(await page.locator('.okh-search-input').inputValue(), 'first diagram');
      const trigger = await page.locator('.okh-search-trigger').boundingBox();
      assert.ok(trigger && trigger.y >= 0 && trigger.y + trigger.height <= 844);
      await page.keyboard.press('Tab');
      assert.equal(await page.locator('.theme-toggle:focus').count(), 1);
      assert.equal(await page.locator('.okh-search-overlay :focus').count(), 0);
    } finally { await browser.close(); }
  });
}

test('query-only history dismisses overlay search and restores its visible trigger', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 } });
  try {
    await openSearchPage(page, route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ entries: makeSearchEntries() }) }), '/search/?q=omega');
    await page.locator('[data-cat="Project"]').click();
    await page.locator('[data-cat="Brand"]').click();
    await page.locator('.okh-search-trigger').focus();
    await openHistorySearch(page, 'omega');
    await page.goBack();
    await settleReadingGeometry(page, 'header');
    assert.equal(new URL(page.url()).searchParams.get('cat'), 'Project');
    assert.equal(await page.locator('[data-cat="Project"]').getAttribute('aria-pressed'), 'true');
    assert.equal(await page.locator('#search-page-input').inputValue(), 'omega');
    assert.equal(await page.locator('#search-results .okh-search-result').count(), 20);
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'false');
    assert.equal(await page.locator('.okh-search-trigger:focus').count(), 1);
    assert.equal(await page.locator('.okh-search-input').inputValue(), 'omega');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator('.okh-search-overlay :focus').count(), 0);
  } finally { await browser.close(); }
});

test('pending history focus cannot replace a newly reopened search interaction', async () => {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'reduce' });
  try {
    await openArticleSection(page);
    await openHistorySearch(page);
    // Deliberately delay animation callbacks to exercise an adversarial ordering.
    await page.evaluate(() => {
      window.__historyFrames = [];
      window.__nativeHistoryFrame = window.requestAnimationFrame;
      window.requestAnimationFrame = callback => window.__historyFrames.push(callback);
    });
    await page.goBack();
    await page.waitForFunction(() => document.querySelector('.okh-search-overlay').dataset.open === 'false');
    assert.ok(await page.evaluate(() => window.__historyFrames.length > 0));
    await openHistorySearch(page, 'mermaid');
    await page.evaluate(() => {
      const queued = window.__historyFrames;
      window.requestAnimationFrame = window.__nativeHistoryFrame;
      queued.forEach(callback => window.requestAnimationFrame(callback));
    });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'true');
    assert.equal(await page.locator('.okh-search-input:focus').count(), 1);
    assert.equal(await page.locator('.okh-search-input').inputValue(), 'mermaid');
    assert.equal(new URL(page.url()).hash, '#toc-widget');
  } finally { await browser.close(); }
});

// Default headless Chromium hides scrollbars without reserving a gutter.
// Native mode removes that default so Linux CI must exercise real classic
// geometry, while Macs retain their actual native overlay-scrollbar behavior.
const requireClassicScrollbars = process.env.SEARCH_REQUIRE_CLASSIC_SCROLLBARS === '1';
function scrollbarLaunchOptions(mode) {
  return { headless: true, ...(mode === 'native' ? { ignoreDefaultArgs: ['--hide-scrollbars'] } : {}) };
}
async function assertScrollbarGeometry(page, mode, context) {
  const gutter = await page.evaluate(() => innerWidth - document.documentElement.clientWidth);
  assert.ok(gutter >= 0, 'Viewport gutter cannot be negative');
  if (mode === 'overlay') assert.equal(gutter, 0, 'Overlay case must have no reserved scrollbar gutter');
  else if (requireClassicScrollbars) assert.ok(gutter > 0, 'CI requires actual classic scrollbar geometry');
  context.diagnostic(`${mode} scrollbar case: ${gutter}px gutter (${gutter > 0 ? 'classic' : 'overlay'})`);
}

for (const scrollbarMode of ['native', 'overlay']) {
  test(`search preserves the native reading position through ${scrollbarMode} scrollbar history`, async (context) => {
    const browser = await chromium.launch(scrollbarLaunchOptions(scrollbarMode));
    const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'no-preference' });
    try {
      await openArticleSection(page);
      const initial = await page.evaluate(() => ({ scroll: scrollY, gutter: innerWidth - document.documentElement.clientWidth }));
      await assertScrollbarGeometry(page, scrollbarMode, context);
      await openHistorySearch(page);
      await page.goBack();
      await settleReadingGeometry(page, '#toc-widget');
      await assertVisibleReadingFocus(page, 'toc-widget');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), '#read-the-story-work-through-the-idea');
      await openHistorySearch(page);
      await page.goForward();
      await settleReadingGeometry(page, '#the-cost-of-a-tidy-lie');
      await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
      assert.ok(Math.abs(await page.evaluate(() => scrollY) - initial.scroll) < 2, 'Search must not rewrite the section entry through scrollbar reflow');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
    } finally { await browser.close(); }
  });
}

test('search preserves a preexisting important stable gutter through ordinary and history dismissal', async () => {
  const browser = await chromium.launch({ headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'no-preference' });
  const styles = () => page.evaluate(() => ({
    gutter: document.documentElement.style.getPropertyValue('scrollbar-gutter'),
    priority: document.documentElement.style.getPropertyPriority('scrollbar-gutter'),
    overflow: document.documentElement.style.overflow,
  }));
  try {
    const article = await readFile(resolve(repositoryRoot, 'writings/first-diagram-is-a-liar/index.html'), 'utf8');
    const fixture = article.replace('<html ', '<html style="scrollbar-gutter: stable both-edges !important; overflow: auto" ');
    assert.notEqual(fixture, article);
    await openArticleSection(page, fixture);
    const initial = await styles();
    assert.deepEqual(initial, { gutter: 'stable both-edges', priority: 'important', overflow: 'auto' });
    await openHistorySearch(page);
    assert.equal((await styles()).gutter, initial.gutter);
    assert.equal((await styles()).priority, initial.priority);
    await page.keyboard.press('Escape');
    assert.deepEqual(await styles(), initial);
    await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
    const link = await page.locator(':focus').boundingBox();
    assert.ok(link && link.y >= 0 && link.y < 844);
    await openHistorySearch(page);
    await page.goBack();
    await settleReadingGeometry(page, '#toc-widget');
    assert.deepEqual(await styles(), initial);
    await assertVisibleReadingFocus(page, 'toc-widget');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').getAttribute('href'), '#read-the-story-work-through-the-idea');
  } finally { await browser.close(); }
});

test('search dismissal keeps a newer gutter declaration from another controller', async () => {
  const browser = await chromium.launch({ headless: true, ignoreDefaultArgs: ['--hide-scrollbars'] });
  const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'no-preference' });
  try {
    await openArticleSection(page);
    await openHistorySearch(page);
    await page.evaluate(() => document.documentElement.style.setProperty('scrollbar-gutter', 'stable both-edges', 'important'));
    await page.keyboard.press('Escape');
    assert.deepEqual(await page.evaluate(() => ({ value: document.documentElement.style.getPropertyValue('scrollbar-gutter'), priority: document.documentElement.style.getPropertyPriority('scrollbar-gutter') })), { value: 'stable both-edges', priority: 'important' });
    await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
    await page.keyboard.press('Tab');
    assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
  } finally { await browser.close(); }
});

for (const scrollbarMode of ['native', 'overlay']) {
  test(`search can open with a missing scrollbar-gutter getter and ${scrollbarMode} scrollbars`, async (context) => {
    const browser = await chromium.launch(scrollbarLaunchOptions(scrollbarMode));
    const page = await browser.newPage({ viewport: { width: 320, height: 844 }, reducedMotion: 'no-preference' });
    try {
      // Emulate an older engine's missing CSS convenience property while retaining
      // the standard CSSStyleDeclaration methods and every other computed value.
      await page.addInitScript(() => {
        const computed = window.getComputedStyle;
        window.getComputedStyle = (element, ...args) => {
          const style = computed.call(window, element, ...args);
          if (element !== document.documentElement) return style;
          return new Proxy(style, { get(target, name) {
            if (name === 'scrollbarGutter') return undefined;
            const value = Reflect.get(target, name, target);
            return typeof value === 'function' ? value.bind(target) : value;
          } });
        };
      });
      await openArticleSection(page);
      assert.equal(await page.evaluate(() => getComputedStyle(document.documentElement).scrollbarGutter), undefined);
      await assertScrollbarGeometry(page, scrollbarMode, context);
      await page.keyboard.press('ControlOrMeta+k');
      assert.equal(await page.locator('.okh-search-overlay').getAttribute('data-open'), 'true');
      await page.locator('.okh-search-input').press('Escape');
      await assertVisibleReadingFocus(page, 'the-cost-of-a-tidy-lie');
      await page.keyboard.press('Tab');
      assert.equal(await page.locator(':focus').getAttribute('href'), firstSectionHref);
    } finally { await browser.close(); }
  });
}

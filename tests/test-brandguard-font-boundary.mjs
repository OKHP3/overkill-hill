import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import path from 'node:path';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const css = await readFile(path.join(root, 'assets/css/theme.css'));
// The headless shell on macOS can render layout without reporting paint timing.
const browser = await chromium.launch({ channel: 'chromium', args: ['--disable-gpu'] });
let count = 0;
try {
  for (const { brand, notice, active, late = false, deferred = false, theme = css } of [
    { brand: '', notice: true, active: false },
    { brand: 'glee-main', notice: true, active: false },
    { brand: 'askjamie-main', notice: false, active: false },
    // A sibling can use the shared script without shipping the local catalog.
    { brand: 'askjamie-main askjamie-brandguard-page', notice: false, theme: 'body {}', active: false },
    { brand: 'askjamie-main', notice: true, theme: 'body { --brandguard-font-policy: 0; }', active: false },
    { brand: 'askjamie-main askjamie-brandguard-page', notice: false, deferred: true, active: false },
    { brand: 'askjamie-main brandguard-bfs-page', notice: false, active: true },
    { brand: 'askjamie-main', notice: true, active: true },
    { brand: 'askjamie-main', notice: true, active: true, late: true },
  ]) {
    const context = await browser.newContext();
    const page = await context.newPage();
    const errors = [], requests = [];
    let release;
    const gate = new Promise(resolve => { release = resolve; });
    page.on('console', message => { if (message.type() === 'error') errors.push(message.text()); });
    await page.route('**/*', async route => {
      const u = new URL(route.request().url());
      requests.push(u.href);
      if (u.origin !== 'https://font-boundary.test') return route.abort();
      if (u.pathname === '/theme.css') return route.fulfill({ contentType: 'text/css', body: theme });
      if (u.pathname === '/assets/js/brandguard-fonts.js') {
        if (late) await gate;
        return route.fulfill({ contentType: 'text/javascript', body: await readFile(path.join(root, 'assets/js/brandguard-fonts.js')) });
      }
      if (u.pathname === '/assets/js/app.js') return route.fulfill({ contentType: 'text/javascript', body: await readFile(path.join(root, 'assets/js/app.js')) });
      // This isolated font boundary does not exercise optional brand analytics.
      if (u.pathname.endsWith('.js')) return route.fulfill({ contentType: 'text/javascript', body: '' });
      if (u.pathname.startsWith('/assets/fonts/')) return route.fulfill({ contentType: 'font/woff2', body: await readFile(path.join(root, u.pathname.slice(1))) });
      return route.fulfill({ contentType: 'text/html', body: `<!doctype html><html data-theme="light"><head>
        <meta http-equiv="Content-Security-Policy" content="default-src 'self'; style-src 'self'; font-src 'self' data:; script-src 'self'">
        <link rel="stylesheet" href="/theme.css" media="${deferred ? 'not all' : 'all'}"></head><body class="${brand}">
        ${notice ? '<aside class="brandguard-demo-notice">Case context</aside>' : ''}
        <main><div class="askjamie-hero-copy"><h1>Font boundary witness</h1><p class="hero-subtitle">Readable text</p></div></main><script defer src="/assets/js/app.js"></script></body></html>` });
    });
    try {
      await page.goto('https://font-boundary.test/', { waitUntil: 'domcontentloaded' });
      const policy = () => page.locator('body').evaluate(el => getComputedStyle(el).getPropertyValue('--brandguard-font-policy').trim());
      assert.equal(await policy() === '1', active, `initial font policy: ${brand || 'OKH'}`);
      if (deferred) {
        await page.waitForFunction(() => performance.getEntriesByName('first-contentful-paint').length > 0);
        await page.locator('link[href="/theme.css"]').evaluate(link => { link.media = 'all'; });
        await page.waitForFunction(() => getComputedStyle(document.body).getPropertyValue('--brandguard-font-policy').trim() === '1');
      }
      let before;
      if (late) {
        assert.equal(await page.locator('body').evaluate(el => el.classList.contains('brandguard-fonts-ready')), false, 'late initialization cannot activate brand aliases');
        await page.waitForFunction(() => performance.getEntriesByType('paint').some(entry => entry.name === 'first-contentful-paint'));
        before = await page.locator('main').boundingBox();
        release();
      }
      await page.waitForTimeout(250);
      await page.evaluate(() => document.fonts.ready);
      const family = await page.locator('body').evaluate(el => getComputedStyle(el).fontFamily);
      assert.equal(await policy() === '1', active || deferred, `final font policy: ${brand || 'OKH'}`);
      if (!active || late) assert.equal(family.includes('BrandGuard Open Sans'), false, 'unready or unrelated pages retain fallback');
      if (!active) assert.equal(requests.some(url => url.includes('/assets/fonts/brandguard-')), false, `only BrandGuard may request its local faces: ${brand || 'OKH'}`);
      assert.equal(requests.filter(url => new URL(url).pathname === '/assets/js/brandguard-fonts.js').length,
        active ? 1 : 0, `catalog requests for ${brand || 'OKH'} (deferred theme: ${deferred})`);
      if (late) {
        assert.equal(await page.evaluate(() => [...document.fonts].some(face => face.family.startsWith('BrandGuard '))), false, 'a late loader must not register faces');
        assert.equal(requests.some(url => url.includes('/assets/fonts/brandguard-')), false, 'late initialization keeps fallback without font requests');
        assert.deepEqual(await page.locator('main').boundingBox(), before, 'late initialization cannot move visible text');
      }
      assert.ok(requests.every(url => new URL(url).origin === 'https://font-boundary.test'), 'no remote font requests under the self-only policy');
      assert.deepEqual(errors, [], 'font declarations must preserve the strict CSP');
      count++;
    } finally { release(); await context.close(); }
  }
} finally { await browser.close(); }
console.log(`PASS ${count} font scope and self-only CSP boundaries`);

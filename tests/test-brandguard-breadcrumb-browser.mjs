import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const css = await readFile(new URL('../assets/css/theme.css', import.meta.url), 'utf8');
const base = 'https://breadcrumb.test/';
const longLabel = 'GPT‑BFS01: BFS Framing Intelligent Futures 🔨🧠';
const widths = [320, 340, 341, 350, 360, 370, 371, 381, 390, 400, 401, 402, 480, 768, 899, 900];

function fixture(kind) {
  const hub = kind === 'hub';
  const classes = kind === 'non-ask' ? '' : hub ? 'askjamie-main askjamie-brandguard-page' : 'askjamie-main';
  const notice = kind === 'case' || kind === 'non-ask';
  return `<!doctype html><html data-theme="light"><head><meta charset="utf-8">
    <link rel="stylesheet" href="/theme.css"></head><body class="${classes}">
    <main><div class="askjamie-hero-copy" style="padding-inline: 1.5rem">
      <p class="eyebrow askjamie-breadcrumb">
        <a class="askjamie-logo askjamie-logo--crumb" href="/#top" aria-label="AskJamie home"><picture>
          <img src="/logo.svg" width="160" height="160" alt="AskJamie logo">
        </picture></a>
        <span class="breadcrumb-separator">/</span>
        <span class="breadcrumb-label">${longLabel}</span>
      </p>
    </div>${notice ? '<aside class="brandguard-demo-notice">Case context</aside>' : ''}</main>
    </body></html>`;
}

async function state(page) {
  return page.evaluate(() => {
    const label = document.querySelector('.breadcrumb-label');
    const link = document.querySelector('.askjamie-logo--crumb');
    const style = getComputedStyle(label);
    const range = document.createRange();
    range.selectNodeContents(label);
    return {
      root: getComputedStyle(document.documentElement).fontSize,
      fontSize: parseFloat(style.fontSize),
      text: label.textContent, wrap: style.whiteSpace, overflowWrap: style.overflowWrap,
      minWidth: style.minWidth, flex: style.flex,
      logo: getComputedStyle(link.querySelector('img')).maxWidth,
      margin: getComputedStyle(link).marginBottom,
      separator: getComputedStyle(document.querySelector('.breadcrumb-separator')).display,
      link: link.getBoundingClientRect().toJSON(),
      crumb: label.parentElement.getBoundingClientRect().toJSON(),
      box: label.getBoundingClientRect().toJSON(),
      lines: [...range.getClientRects()].map(r => r.toJSON()),
    };
  });
}

function assertLabelFits({ box, crumb, lines, text, link }, width) {
  assert.equal(text, longLabel);
  assert.ok(lines.length && box.width > 0 && box.height > 0);
  assert.ok(box.left >= Math.max(0, crumb.left) - 1 && box.right <= Math.min(width, crumb.right) + 1,
    'The label must fit the breadcrumb and viewport');
  if (width <= 401) assert.ok(box.top >= link.bottom - 1, 'The label must sit below the home link');
  for (const line of lines) {
    assert.ok(line.left >= box.left - 1 && line.right <= box.right + 1, 'Text extends past a side of the label');
    assert.ok(line.top >= box.top - 1 && line.bottom <= box.bottom + 1, 'Text extends past the label height');
  }
}

async function checkHomeLink(page) {
  await page.keyboard.press('Tab');
  const focused = await page.evaluate(() => {
    const link = document.querySelector('.askjamie-logo--crumb');
    const style = getComputedStyle(link), r = link.getBoundingClientRect();
    return document.activeElement === link && style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0 &&
      r.left >= 0 && r.right <= innerWidth && r.top >= 0 && r.bottom <= innerHeight &&
      link.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2));
  });
  assert.ok(focused, 'The home link receives visible keyboard focus and is reachable');
  await page.keyboard.press('Enter');
  await page.waitForURL(base + '#top');
}

const browser = await chromium.launch({ headless: true });
try {
  for (const width of widths) for (const kind of ['hub', 'case', 'ordinary', 'non-ask']) {
    const page = await browser.newPage({ viewport: { width, height: 800 }, reducedMotion: 'reduce' });
    await page.route('**/*', route => {
      const url = route.request().url();
      if (url === base || url === base + '?enlarged') return route.fulfill({ contentType: 'text/html', body: fixture(kind) });
      if (url === base + 'theme.css') return route.fulfill({ contentType: 'text/css', body: css });
      if (url === base + 'logo.svg') return route.fulfill({ contentType: 'image/svg+xml',
        body: '<svg xmlns="http://www.w3.org/2000/svg" width="160" height="160"><circle cx="80" cy="80" r="78"/></svg>' });
      return route.abort();
    });
    try {
      await page.goto(base);
      await page.locator('picture img').evaluate(img => img.decode());
      const normal = await state(page);
      if (kind === 'non-ask') {
        await page.evaluate(() => document.body.classList.add('askjamie-brandguard-page'));
        assert.deepEqual(await state(page), normal, 'Hub marker and case notice must not activate Ask rules alone');
        continue;
      }
      const brandguard = kind !== 'ordinary';
      const mobile = brandguard && width <= 899;
      const hub = kind === 'hub' && mobile;
      assert.equal(normal.root, '16px');
      assert.equal(normal.logo, hub ? '120px' : '192px');
      assert.equal(normal.margin, hub ? '0px' : '16px');
      assert.equal(normal.text, longLabel);
      assert.ok(normal.lines.length && normal.box.width > 0 && normal.link.width * normal.link.height > 0);
      assert.equal(normal.wrap, brandguard ? 'normal' : 'nowrap');
      assert.equal(normal.separator === 'none', mobile && width <= 401);
      if (brandguard) {
        assert.equal(normal.overflowWrap, 'anywhere');
        assertLabelFits(normal, width);
      }
      if (mobile) {
        if (width <= 401) {
          assert.equal(normal.minWidth, '0px');
          assert.equal(normal.flex, '1 1 100%');
        } else if (hub) {
          const shortWidth = await page.locator('.breadcrumb-label').evaluate(label => {
            const text = label.textContent;
            label.textContent = 'Hub';
            const width = label.getBoundingClientRect().width;
            label.textContent = text;
            return width;
          });
          assert.ok(shortWidth >= 244, 'Keep the hub label reservation when space permits');
        }
      }
      await checkHomeLink(page);
      if (brandguard) {
        // A larger rem can clip text while the document still reports no overflow.
        await page.goto(base + '?enlarged');
        await page.locator('picture img').evaluate(img => img.decode());
        await page.evaluate(() => { document.documentElement.style.fontSize = '32px'; });
        const large = await state(page);
        assert.equal(large.root, '32px');
        assert.ok(large.fontSize >= normal.fontSize * 1.99, 'The breadcrumb text must actually enlarge');
        assertLabelFits(large, width);
        await checkHomeLink(page);
        if (kind === 'case' && width === 360) {
          await page.locator('.breadcrumb-label').evaluate(label => {
            label.style.height = '1em';
            label.style.overflow = 'hidden';
          });
          const clipped = await state(page);
          assert.throws(() => assertLabelFits(clipped, width), /past the label height/);
        }
      }
    } catch (error) {
      throw new Error(`${kind} ${width}px: ${error.message}`, { cause: error });
    } finally {
      await page.close();
    }
  }
} finally {
  await browser.close();
}
console.log(`PASS: ${widths.length} BrandGuard widths, hub, case, ordinary and non-Ask controls`);

import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { chromium } from 'playwright';

const read = path => readFile(new URL('../' + path, import.meta.url), 'utf8');
const css = await read('assets/css/theme.css');
const footers = new Map();
for (const route of ['/projects/', '/en-gb/about/', '/de/about/', '/es/projects/', '/fr/projects/']) {
  const html = await read(route.slice(1) + 'index.html');
  const footer = html.match(/<footer class="site-footer"[\s\S]*?<\/footer>/)?.[0];
  assert.ok(footer, route);
  footers.set(route, footer);
}
const browser = await chromium.launch();
let samples = 0;

async function checkFocus(page, href) {
  const result = await page.evaluate(() => {
    const link = document.activeElement;
    const style = getComputedStyle(link);
    const gap = parseFloat(style.outlineOffset) + parseFloat(style.outlineWidth);
    return {
      href: link.getAttribute('href'),
      outline: style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0,
      visible: link.offsetWidth > 0 && !scrollX && [...link.getClientRects()].filter(r => r.width).every(r =>
        r.left >= gap && r.right <= innerWidth - gap && r.top >= gap && r.bottom <= innerHeight - gap &&
        link.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2))),
    };
  });
  assert.deepEqual(result, { href, outline: true, visible: true });
}

try {
  for (const fonts of [true, false]) {
    const page = await browser.newPage({ reducedMotion: 'reduce' });
    try {
      await page.route('**/*', async route => {
        const path = new URL(route.request().url()).pathname;
        if (path === '/theme.css') return route.fulfill({ contentType: 'text/css', body: css });
        if (fonts && /^\/assets\/fonts\/[\w-]+\.woff2$/.test(path)) {
          return route.fulfill({ contentType: 'font/woff2', body: await readFile(new URL('..' + path, import.meta.url)) });
        }
        if (footers.has(path)) {
          return route.fulfill({ contentType: 'text/html', body:
            '<!doctype html><html data-theme="dark"><meta charset="utf-8"><link rel="stylesheet" href="/theme.css"><body>' +
            footers.get(path) + '<button>After footer</button></body></html>' });
        }
        return route.abort();
      });
      // Measure the footer itself. Page-level overflow clipping can mask a broken grid.
      for (const route of footers.keys()) {
        await page.goto('https://footer.test' + route);
        for (const size of [16, 32]) {
          await page.evaluate(async size => {
            document.querySelector('#current-year').textContent = '2026';
            document.documentElement.style.fontSize = size + 'px';
            await document.fonts.ready;
          }, size);
          for (const width of [320, 350, 360, 375, 400, 639, 640, 641, 899, 900, 901, 1279, 1280, 1281]) {
            await page.setViewportSize({ width, height: 720 });
            const label = [route, fonts, size, width].join(' ');
            const state = await page.evaluate(() => {
              const footer = document.querySelector('footer');
              const grid = footer.querySelector('.footer-grid');
              const bottom = footer.querySelector('.footer-bottom');
              const copyright = bottom.querySelector('p').getBoundingClientRect();
              const heading = footer.querySelector('h3');
              const mail = footer.querySelector('a[href^="mailto:"]');
              const range = document.createRange();
              const splitWords = [heading, mail].filter(Boolean).flatMap(element => {
                const walker = document.createTreeWalker(element, NodeFilter.SHOW_TEXT);
                const fragments = [];
                while (walker.nextNode()) {
                  const node = walker.currentNode;
                  for (const match of node.data.matchAll(/\S+/g)) {
                    range.setStart(node, match.index);
                    range.setEnd(node, match.index + match[0].length);
                    if (range.getClientRects().length > 1) fragments.push(match[0]);
                  }
                }
                return fragments;
              });
              range.selectNodeContents(footer);
              return {
                centered: Math.abs(copyright.left + copyright.right - innerWidth) <= 2,
                fits: [footer, grid, bottom].every(x => x.scrollWidth <= x.clientWidth + 1) &&
                  [...range.getClientRects()].every(r => r.left >= -1 && r.right <= innerWidth + 1),
                fonts: [...document.fonts].some(font => font.status === 'loaded'),
                columns: getComputedStyle(grid).gridTemplateColumns.split(' ').length,
                mail: mail?.textContent,
                splitWords,
              };
            });
            assert.ok(state.fits, label);
            assert.ok(state.centered, label);
            assert.equal(state.fonts, fonts, label);
            if (route !== '/fr/projects/') assert.equal(state.mail, 'contact@overkillhill.com', label);
            assert.deepEqual(state.splitWords, [], label);
            if (size === 16 && width >= 900) assert.equal(state.columns, 3, label);
            if (route === '/projects/' && size === 32 && width === 360) {
              await page.locator('.footer-column:has(a[href^="mailto:"])').evaluate(column => {
                [...column.previousElementSibling.querySelectorAll('a')].at(-1).focus();
              });
              await page.keyboard.press('Tab');
              await checkFocus(page, 'mailto:contact@overkillhill.com');
              await page.getByRole('button').focus();
              await page.keyboard.press('Shift+Tab');
              await checkFocus(page, 'https://replit.com/refer/overkillhillp3/');
            }
            samples++;
          }
        }
      }
    } finally { await page.close(); }
  }
} finally { await browser.close(); }
console.log(`PASS ${samples} footer layouts with served and fallback fonts`);

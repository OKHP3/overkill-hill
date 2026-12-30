import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright';

const origin = 'https://project-focus.test';
const route = '/projects/kierans-lifetrkr/';
const status = '.forge-masthead [data-project-status-disclosure] details';
const summary = status + ' > summary';
const source = status + ' a';

async function checkFocus(page, selector, label) {
  const result = await page.locator(selector).evaluate(async el => {
    await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
    const style = getComputedStyle(el);
    const gap = parseFloat(style.outlineOffset) + parseFloat(style.outlineWidth);
    const header = document.querySelector('.site-header').getBoundingClientRect();
    const boxes = [...el.getClientRects()].filter(box => box.width && box.height);
    return {
      focused: el.matches(':focus-visible'),
      outlined: style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0,
      visible: boxes.length > 0 && boxes.every(box =>
        box.left >= gap && box.right <= innerWidth - gap &&
        box.top >= Math.max(0, header.bottom) + gap && box.bottom <= innerHeight - gap &&
        el.contains(document.elementFromPoint(box.left + box.width / 2, box.top + box.height / 2))),
    };
  });
  assert.deepEqual(result, { focused: true, outlined: true, visible: true }, label);
}

const browser = await chromium.launch();
try {
  for (const height of [375, 390, 450]) {
    const page = await browser.newPage({ viewport: { width: 844, height }, reducedMotion: 'reduce' });
    await page.route('**/*', async handler => {
      const url = new URL(handler.request().url());
      if (url.origin !== origin) return handler.abort();
      const file = url.pathname === route ? route + 'index.html' : url.pathname;
      if (file !== route + 'index.html' && !file.startsWith('/assets/')) return handler.abort();
      await handler.fulfill({ path: fileURLToPath(new URL('..' + file, import.meta.url)) });
    });
    await page.goto(origin + route);
    const dialog = page.locator('#capability-transition-dialog[open]');
    if (await dialog.count()) await page.getByRole('button', { name: 'Close transition announcement' }).click();
    await page.evaluate(() => document.fonts.ready);
    const details = page.locator(status);
    assert.equal(await details.evaluate(el => el.open), false);
    await page.locator('main .breadcrumb a[href="/projects/"]').focus();
    await page.keyboard.press('Tab');
    await checkFocus(page, summary, height + 'px entry');
    await page.keyboard.press('Enter');
    assert.equal(await details.evaluate(el => el.open), true);
    await checkFocus(page, summary, height + 'px expanded');
    await page.keyboard.press('Tab');
    await checkFocus(page, source, height + 'px source');
    await page.keyboard.press('Shift+Tab');
    await checkFocus(page, summary, height + 'px return');
    await page.keyboard.press('Enter');
    assert.equal(await details.evaluate(el => el.open), false);
    await checkFocus(page, summary, height + 'px collapsed');
    await page.keyboard.press('Tab');
    await checkFocus(page, '.forge-masthead .hero-ctas a:first-child', height + 'px project action');
    await page.keyboard.press('Shift+Tab');
    await checkFocus(page, summary, height + 'px reverse entry');

    // Search restores the opener even if the reader has scrolled past it.
    const before = await page.locator(summary).evaluate(el => {
      window.scrollBy({ top: el.getBoundingClientRect().bottom - 1, behavior: 'instant' });
      return scrollY;
    });
    await page.keyboard.press('Control+k');
    await page.locator('.okh-search-input:focus').waitFor();
    if (height === 390) {
      // Clicking the panel padding can leave no relatedTarget on return.
      await page.locator('.okh-search-footer').click({ position: { x: 3, y: 3 } });
      assert.ok(await page.evaluate(() => document.activeElement === document.body));
    }
    await page.keyboard.press('Escape');
    await page.locator(summary + ':focus').waitFor({ state: 'attached' });
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.equal(await page.evaluate(() => scrollY), before, height + 'px Search return');
    await page.close();
  }
} finally {
  await browser.close();
}
console.log('PASS project status keyboard focus and Search return at three landscape heights');

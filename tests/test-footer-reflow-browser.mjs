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
    const header = document.querySelector('.site-header')?.getBoundingClientRect().bottom ?? 0;
    return {
      href: link.getAttribute('href'),
      outline: style.outlineStyle !== 'none' && parseFloat(style.outlineWidth) > 0,
      visible: link.offsetWidth > 0 && !scrollX && [...link.getClientRects()].filter(r => r.width).every(r =>
        r.left >= gap && r.right <= innerWidth - gap && r.top >= Math.max(0, header) + gap && r.bottom <= innerHeight - gap &&
        link.contains(document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2))),
    };
  });
  assert.deepEqual(result, { href, outline: true, visible: true });
}

async function settleLayout(page) {
  await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
}

async function checkWrappedMailTabOrder(page, mail) {
  const legal = page.locator('footer a[href="/legal/"]');
  const next = page.locator('footer a[href^="https://ko-fi.com/"]');
  const address = 'mailto:contact@overkillhill.com';
  await legal.focus();
  // Start with just the first line visible. Native Tab may reveal the text
  // without leaving room for the outline on the last line.
  await mail.evaluate(link => {
    const rects = [...link.getClientRects()].filter(rect => rect.width);
    const first = rects[0];
    if (rects.length < 2 || rects.at(-1).top <= first.top) throw new Error('Expected a wrapped footer address');
    window.scrollBy({ top: first.bottom - innerHeight, behavior: 'instant' });
  });
  assert.ok(await mail.evaluate(link => link.getBoundingClientRect().bottom > innerHeight));
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, address);
  await page.keyboard.press('Tab');
  assert.ok(await next.evaluate(link => document.activeElement === link));
  await mail.evaluate(link => {
    window.scrollBy({ top: link.getBoundingClientRect().top + 2, behavior: 'instant' });
  });
  assert.ok(await mail.evaluate(link => link.getBoundingClientRect().top < 0));
  await page.keyboard.press('Shift+Tab');
  await settleLayout(page);
  await checkFocus(page, address);

  // Closing search restores focus without undoing a reader's manual scroll.
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await page.keyboard.press('/');
  await page.waitForFunction(() => document.activeElement.matches('.okh-search-input'));
  await page.keyboard.press('Escape');
  await settleLayout(page);
  assert.ok(await mail.evaluate(link => document.activeElement === link && window.scrollY === 0));
}

async function checkPhoneMenu(page, size) {
  // A fixed menu can scroll sideways even when the document fits the phone.
  const toggle = page.locator('.nav-toggle');
  await toggle.focus();
  await page.keyboard.press('Enter');
  const menu = page.locator('.primary-nav');
  await menu.locator('a:focus').waitFor({ state: 'visible' });
  await settleLayout(page);
  const overflow = await menu.evaluate(nav => nav.scrollWidth - nav.clientWidth);
  assert.equal(overflow, 0, `Phone menu overflow at ${size}px root`);

  const links = await menu.locator('a[href]').all();
  for (const [index, link] of links.entries()) {
    if (index) {
      await page.keyboard.press('Tab');
      await settleLayout(page);
    }
    const visible = await link.evaluate(el => {
      const nav = el.closest('nav');
      const panel = nav.getBoundingClientRect();
      const box = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      const gap = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
      return document.activeElement === el && el.matches(':focus-visible') && gap > 0 &&
        nav.scrollLeft === 0 && box.left >= gap && box.right <= innerWidth - gap &&
        box.top >= panel.top + gap && box.bottom <= panel.bottom - gap &&
        el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
    });
    assert.ok(visible, `Menu link ${index + 1} at ${size}px root needs visible keyboard focus`);
  }
  await page.keyboard.press('Escape');
  assert.ok(await toggle.evaluate(el => document.activeElement === el && el.getAttribute('aria-expanded') === 'false'));
}

async function checkLandscapeResize(page) {
  const header = page.locator('.site-header');
  const toggle = page.locator('.nav-toggle');
  const position = () => header.evaluate(el => getComputedStyle(el).position);
  await page.setViewportSize({ width: 667, height: 1200 });
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await settleLayout(page);
  assert.equal(await position(), 'sticky');
  await page.evaluate(() => window.scrollTo({ top: 1500, behavior: 'instant' }));
  await toggle.focus();
  await page.keyboard.press('Enter');
  await page.locator('.primary-nav a:focus').waitFor({ state: 'visible' });
  await page.setViewportSize({ width: 667, height: 375 });
  await settleLayout(page);
  const onScreen = el => {
    const box = el.getBoundingClientRect();
    return box.top >= 0 && box.bottom <= innerHeight &&
      el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
  };
  assert.ok(await page.locator('.primary-nav a:focus').evaluate(onScreen), 'Keep the focused menu link visible');
  await page.keyboard.press('Escape');
  assert.ok(await page.locator('.nav-toggle:focus').evaluate(onScreen));
  const banner = page.locator('.site-specials--okh .site-specials-link');
  const checkBanner = async () => {
    await settleLayout(page);
    assert.ok(await banner.evaluate(link => {
      const box = link.getBoundingClientRect();
      const style = getComputedStyle(link);
      const gap = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
      const text = document.createRange();
      text.selectNodeContents(link);
      return link.matches(':focus-visible') && style.outlineStyle !== 'none' &&
        parseFloat(style.outlineWidth) > 0 && box.top >= gap && box.bottom <= innerHeight - gap &&
        box.left >= gap && box.right <= innerWidth - gap && [...text.getClientRects()].every(rect =>
          link.contains(document.elementFromPoint(rect.left + rect.width / 2, rect.top + rect.height / 2)));
    }), 'Keep the wrapped Forge announcement and its outline visible');
  };
  await page.keyboard.press('Tab');
  await checkBanner();
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, '/#forge');
  await page.keyboard.press('Shift+Tab');
  await checkBanner();

  // Open search before the next frame, with the top or bottom of the link clipped.
  for (const edge of ['top', 'bottom']) {
    await toggle.focus();
    if (edge === 'bottom') {
      // Fallback fonts may wrap onto fewer lines on another platform.
      const bottom = await banner.evaluate(link => scrollY + link.getBoundingClientRect().bottom);
      await page.setViewportSize({ width: 667, height: Math.min(375, Math.floor(bottom) - 12) });
      await settleLayout(page);
    }
    await banner.evaluate((link, edge) => {
      const box = link.getBoundingClientRect();
      const top = edge === 'top' ? scrollY + box.top + 12 : scrollY + box.bottom - innerHeight - 12;
      window.scrollTo({ top, behavior: 'instant' });
    }, edge);
    await settleLayout(page);
    assert.ok(await banner.evaluate((link, edge) => {
      const box = link.getBoundingClientRect();
      return box.height + 16 <= innerHeight && box.top < innerHeight && box.bottom > 0 &&
        (edge === 'top' ? box.top < 0 : box.bottom > innerHeight);
    }, edge), `Start with the ${edge} of a fitting announcement clipped`);
    await banner.evaluate(link => {
      link.focus({ preventScroll: true });
      link.dispatchEvent(new KeyboardEvent('keydown', { key: '/', bubbles: true, cancelable: true }));
    });
    await page.waitForFunction(() => document.activeElement.matches('.okh-search-input'));
    const lockedScroll = await page.evaluate(() => scrollY);
    await page.keyboard.press('Escape');
    await checkBanner();
    assert.equal(await page.evaluate(() => scrollY), lockedScroll);
  }
  await page.setViewportSize({ width: 667, height: 375 });
  await settleLayout(page);

  // Closing search deliberately restores focus without moving the page.
  for (const offset of [300, 1200]) {
    await page.evaluate(top => window.scrollTo({ top, behavior: 'instant' }), offset);
    await page.keyboard.press('/');
    await page.waitForFunction(() => document.activeElement.matches('.okh-search-input'));
    await page.keyboard.press('Escape');
    await settleLayout(page);
    assert.ok(await banner.evaluate((link, y) => document.activeElement === link && scrollY === y, offset));
  }

  // Scrolling over the pinned header leaves the page below the open menu.
  await page.setViewportSize({ width: 667, height: 1200 });
  await page.evaluate(() => window.scrollTo({ top: 0, behavior: 'instant' }));
  await settleLayout(page);
  await toggle.focus();
  await page.keyboard.press('Enter');
  await page.locator('.primary-nav a:focus').waitFor({ state: 'visible' });
  await page.evaluate(() => window.scrollTo({ top: 1500, behavior: 'instant' }));
  const height = await banner.evaluate(el => Math.floor(el.getBoundingClientRect().bottom) - 12);
  await page.setViewportSize({ width: 667, height });
  await settleLayout(page);
  assert.ok(await page.locator('.primary-nav a:focus').evaluate(onScreen));
  const readingPosition = await page.evaluate(() => scrollY);
  await page.keyboard.press('Escape');
  await settleLayout(page);
  assert.ok(readingPosition > 0 && await toggle.evaluate(onScreen));
  assert.equal(await page.evaluate(() => scrollY), readingPosition, 'Escape should keep the reading position');
  assert.ok(await banner.evaluate(el => el.getBoundingClientRect().bottom > innerHeight));
  await page.keyboard.press('Tab');
  await checkBanner();
  for (const nextHeight of [height - 40, height + 180, height - 40]) {
    await page.setViewportSize({ width: 667, height: nextHeight });
    await checkBanner();
    assert.equal(await page.evaluate(() => scrollY), readingPosition);
    if (nextHeight > height) assert.equal(await header.evaluate(el => el.getBoundingClientRect().top), 0);
  }
  await page.keyboard.press('Shift+Tab');
  await settleLayout(page);
  assert.ok(await page.locator('.nav-toggle:focus').evaluate(onScreen));
  assert.equal(await header.evaluate(el => el.getBoundingClientRect().top), 0);
  assert.equal(await page.evaluate(() => scrollY), readingPosition, 'Reverse Tab should keep the reading position');
  await page.keyboard.press('Tab');
  await page.keyboard.press('/');
  await page.waitForFunction(() => document.activeElement.matches('.okh-search-input'));
  await page.keyboard.press('Escape');
  await checkBanner();
  assert.equal(await page.evaluate(() => scrollY), readingPosition);
  await page.keyboard.press('Tab');
  await settleLayout(page);
  assert.ok(await page.locator('main .hero-eyebrow a:focus').count());
  await checkFocus(page, '/#forge');

  await page.evaluate(() => {
    document.documentElement.style.fontSize = '16px';
    window.scrollTo({ top: 0, behavior: 'instant' });
  });
  await settleLayout(page);
  await page.evaluate(() => window.scrollTo({ top: 800, behavior: 'instant' }));
  assert.equal(await position(), 'sticky');
  assert.ok(await toggle.evaluate(onScreen));
  await toggle.focus();
  const normalPosition = await page.evaluate(() => scrollY);
  await page.keyboard.press('Tab');
  await checkBanner();
  assert.equal(await page.evaluate(() => scrollY), normalPosition, 'A visible announcement should not move the page');
  await page.keyboard.press('Shift+Tab');
  await settleLayout(page);
  assert.ok(await page.locator('.nav-toggle:focus').evaluate(onScreen));
  assert.equal(await page.evaluate(() => scrollY), normalPosition);
}

async function checkMenuPress(page) {
  await page.setViewportSize({ width: 767, height: 1200 });
  await page.evaluate(() => {
    document.documentElement.style.fontSize = '32px';
    window.scrollTo({ top: 0, behavior: 'instant' });
  });
  await settleLayout(page);
  const toggle = page.locator('.nav-toggle');
  const first = page.locator('.primary-nav a').first();
  const open = async () => {
    await toggle.focus();
    await page.keyboard.press('Enter');
    await page.locator('.primary-nav a:focus').waitFor({ state: 'visible' });
    await settleLayout(page);
    assert.ok(await first.evaluate(a => a === document.activeElement));
  };
  await open();
  await page.evaluate(() => window.scrollTo({ top: 1500, behavior: 'instant' }));
  await page.setViewportSize({ width: 767, height: 375 });
  await settleLayout(page);
  const offset = await page.evaluate(() => scrollY);
  assert.ok(offset > 0);
  const point = await first.evaluate(a => {
    const text = document.createRange();
    text.selectNodeContents(a);
    const r = text.getBoundingClientRect();
    return { x: r.left + r.width / 2, y: r.top + r.height / 2 };
  });
  const hitsLink = () => first.evaluate((a, p) => a.contains(document.elementFromPoint(p.x, p.y)), point);
  assert.ok(await hitsLink());
  await page.mouse.move(point.x, point.y);
  await page.mouse.down();
  try {
    // Model WebKit clearing link focus between mouse down and mouse up.
    await first.evaluate(a => a.blur());
    await settleLayout(page);
    assert.ok(await hitsLink(), 'The pressed link must stay under the pointer after focus leaves');
    await page.keyboard.press('Escape');
    await settleLayout(page);
  } finally {
    await page.mouse.up();
  }
  assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
  assert.ok(await toggle.evaluate(el => el === document.activeElement));
  assert.equal(await page.evaluate(() => scrollY), offset);
  for (const immediate of [true, false]) {
    await open();
    if (immediate) {
      // Close in the same task, before the search input takes focus.
      await page.evaluate(() => {
        for (const key of ['/', 'Escape']) {
          document.activeElement.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
        }
      });
    } else {
      await page.keyboard.press('/');
      await page.waitForFunction(() => document.activeElement.matches('.okh-search-input'));
      await page.keyboard.press('Escape');
    }
    await settleLayout(page);
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    assert.ok(await page.locator('.okh-search-trigger:focus').count());
    assert.equal(await page.evaluate(() => scrollY), offset, 'Dismissing search should preserve the reading position');
  }
  await open();
  await page.locator('.primary-nav a').last().focus();
  for (let i = 0; i < 8 && !await page.locator('.site-specials-link:focus').count(); i++) {
    await page.keyboard.press('Tab');
    await settleLayout(page);
  }
  assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
  assert.ok(await page.locator('.site-specials-link:focus').evaluate(a => {
    const text = document.createRange();
    text.selectNodeContents(a);
    const lines = [...text.getClientRects()];
    return a.matches(':focus-visible') && lines.length > 0 && lines.every(r =>
      a.contains(document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2)));
  }));
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, '/#forge');
  await open();
  await first.click();
  await page.waitForURL('https://footer.test/#forge');
  assert.ok(await page.locator('#forge').isVisible());
}

async function checkDropdownFocus(page, parent) {
  const panel = parent.locator('+ .submenu');
  const links = await panel.locator('a[href]').all();
  assert.ok(links.length >= 5 && await panel.evaluate(el => el.scrollHeight > el.clientHeight),
    'Exercise a scrolling Projects dropdown');
  const y = await page.evaluate(() => scrollY);
  const checkLink = async (link, step) => {
    assert.ok(await link.evaluate(el => {
      const menu = el.closest('.submenu');
      const rect = menu.getBoundingClientRect();
      const top = rect.top + menu.clientTop;
      const left = rect.left + menu.clientLeft;
      const box = el.getBoundingClientRect();
      const style = getComputedStyle(el);
      const gap = parseFloat(style.outlineWidth) + parseFloat(style.outlineOffset);
      return el.matches(':focus-visible') && style.outlineStyle !== 'none' &&
        parseFloat(style.outlineWidth) > 0 && gap > 0 &&
        box.top >= Math.max(0, top) + gap && box.bottom <= Math.min(innerHeight, top + menu.clientHeight) - gap &&
        box.left >= Math.max(0, left) + gap && box.right <= Math.min(innerWidth, left + menu.clientWidth) - gap &&
        el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
    }), `${step} must reveal the focus outline for ${await link.getAttribute('href')}`);
  };
  // Reverse before leaving the last link. Leaving the menu closes it.
  for (const [key, stops] of [['Tab', links], ['Shift+Tab', links.slice(0, -1).reverse()]]) {
    for (const link of stops) {
      await page.keyboard.press(key);
      await settleLayout(page);
      await checkLink(link, key);
      if (key === 'Tab' && link === links[3]) {
        const resize = async height => {
          await page.setViewportSize({ width: 769, height });
          await settleLayout(page);
          assert.equal(await page.evaluate(() => scrollY), y);
        };
        await resize(320);
        await checkLink(link, 'Shrinking the window');
        await resize(375);
        await checkLink(link, 'Restoring the window');

        // The menu can still be visible when the top of the header has scrolled away.
        const position = async clearance => link.evaluate((a, gap) => {
          const menu = a.closest('.submenu');
          const bottom = menu.getBoundingClientRect().top + menu.clientTop + menu.clientHeight;
          menu.scrollTop += Math.round(a.getBoundingClientRect().bottom - bottom + gap);
          return menu.scrollTop;
        }, clearance);
        // A width change can leave the panel size unchanged before the next shrink.
        await page.setViewportSize({ width: 784, height: 375 });
        await settleLayout(page);
        await position(16);
        await page.evaluate(() => window.scrollTo({ top: 130, behavior: 'instant' }));
        await settleLayout(page);
        await checkLink(link, 'Before a rapid resize');
        await page.setViewportSize({ width: 784, height: 345 });
        await page.setViewportSize({ width: 784, height: 320 });
        await settleLayout(page);
        await checkLink(link, 'Shrinking on a scrolled page');
        assert.equal(await page.evaluate(() => scrollY), 130);
        await page.evaluate(top => window.scrollTo({ top, behavior: 'instant' }), y);
        await resize(375);

        // A link already clipped by deliberate scrolling must stay put.
        const offset = await position(-10);
        assert.ok(await link.evaluate(a => {
          const menu = a.closest('.submenu');
          const bottom = menu.getBoundingClientRect().top + menu.clientTop + menu.clientHeight;
          const box = a.getBoundingClientRect();
          return box.top < bottom && box.bottom > bottom;
        }));
        await resize(320);
        assert.equal(await panel.evaluate(el => el.scrollTop), offset);
        assert.ok(await link.evaluate(el => el.matches(':focus-visible')));
        await resize(375);
        await position(16);
        await checkLink(link, 'Resuming keyboard navigation');

        // Writings has no language switcher. A second line on the Projects
        // label used to shift the page when the window narrowed by 15px.
        await page.setViewportSize({ width: 784, height: 375 });
        await settleLayout(page);
        await page.evaluate(() => window.scrollTo({ top: 50, behavior: 'instant' }));
        await settleLayout(page);
        await checkLink(link, 'Before narrowing the navigation');
        const geometry = () => parent.evaluate(a => ({
          lines: a.getClientRects().length,
          top: a.nextElementSibling.getBoundingClientRect().top,
          heading: document.querySelector('h1').getBoundingClientRect().top,
          size: getComputedStyle(document.documentElement).fontSize,
        }));
        const initial = await geometry();
        assert.equal(await page.evaluate(() => scrollY), 50);
        for (const width of [769, 784]) {
          await page.setViewportSize({ width, height: 320 });
          await settleLayout(page);
          assert.equal(await page.evaluate(() => scrollY), 50, 'Resizing the navigation must not scroll the page');
          const current = await geometry();
          if (initial.size === '32px') {
            assert.equal(current.lines, initial.lines, 'Keep the Projects label on the same number of lines');
          }
          assert.ok(Math.abs(current.top - initial.top) <= 1, 'Keep the dropdown steady even if its label wraps');
          assert.ok(Math.abs(current.heading - initial.heading) <= 1, 'Keep the reading position steady');
          await checkLink(link, `After resizing to ${width}px`);
        }
        await page.evaluate(top => window.scrollTo({ top, behavior: 'instant' }), y);
        await resize(375);
      }
    }
  }
  await page.keyboard.press('Shift+Tab');
  assert.ok(await parent.evaluate(el => el.matches(':focus-visible')));
  assert.equal(await page.evaluate(() => scrollY), y, 'Only the dropdown should scroll');
}

async function checkNavCollapse(page) {
  // The other header checks deliberately exercise fallback fonts.
  const logo = await readFile(new URL('../assets/img/murderbird-v2-icon-nav-96.png', import.meta.url));
  await page.route('https://footer.test/assets/img/murderbird-v2-icon-nav-96.png', route =>
    route.fulfill({ contentType: 'image/png', body: logo }));
  await page.route(/^https:\/\/footer\.test\/assets\/fonts\/[\w-]+\.woff2$/, async route => {
    const path = new URL(route.request().url()).pathname;
    return route.fulfill({ contentType: 'font/woff2', body: await readFile(new URL('..' + path, import.meta.url)) });
  });
  const resize = async width => {
    await page.setViewportSize({ width, height: 375 });
    await settleLayout(page);
  };
  const nav = page.locator('.primary-nav');
  const first = nav.locator('a').first();
  const toggle = page.locator('.nav-toggle');
  const banner = page.locator('.site-specials-link');
  for (const size of [16, 24, 32]) {
    await resize(768);
    await page.goto('https://footer.test/projects/');
    await page.evaluate(async size => {
      document.documentElement.style.fontSize = size + 'px';
      await document.fonts.ready;
    }, size);
    await settleLayout(page);
    assert.ok(await page.evaluate(() => [...document.fonts].some(font => font.status === 'loaded')));
    await toggle.focus();
    await page.keyboard.press('Enter');
    await page.locator('.primary-nav a:focus').waitFor({ state: 'visible' });
    await resize(769);
    assert.ok(await first.evaluate(el => {
      const lines = [...el.getClientRects()].filter(box => box.width && box.height);
      return el.matches(':focus-visible') && lines.length > 0 && lines.every(box =>
        box.left >= 5 && box.right <= innerWidth - 5 && box.top >= 5 && box.bottom <= innerHeight - 5 &&
        el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2)));
    }), 'Keep the first link and its keyboard focus outline in view after widening');
    const desktop = await nav.evaluate(menu => {
      const header = menu.closest('.site-header');
      const controls = header.querySelectorAll('.logo img, .lang-switch-toggle, .okh-search-trigger, .theme-toggle');
      const visible = el => {
        const box = el.getBoundingClientRect();
        return box.width >= 36 && box.left >= 0 && box.right <= innerWidth &&
          box.top >= 0 && box.bottom <= innerHeight &&
          el.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
      };
      return {
        overflow: document.documentElement.scrollWidth - innerWidth,
        controls: [...controls].map(visible),
      };
    });
    assert.deepEqual(desktop, { overflow: 0, controls: [true, true, true, true] },
      `Keep home, language, Search and theme visible after widening at ${size}px root`);
    await resize(768);
    assert.equal(await toggle.getAttribute('aria-expanded'), 'false');
    assert.equal(await nav.getAttribute('aria-hidden'), 'true');
    assert.ok(await nav.evaluate(el => el.inert));
    // An inert panel can still paint over the toggle and pass a hit test.
    assert.ok(await nav.evaluate(el => el.getBoundingClientRect().bottom <= 0),
      'The closed menu must clear the entire header at enlarged text sizes');
    assert.ok(await toggle.evaluate(el => {
      const rect = el.getBoundingClientRect();
      return el.matches(':focus-visible') && rect.top >= 5 && rect.bottom <= innerHeight - 5 &&
        el.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2));
    }), 'Collapsing the focused navigation should return focus to the visible menu button');
    await page.keyboard.press('Tab');
    assert.ok(await banner.evaluate(el => el.matches(':focus')));
    await resize(769);
    await resize(768);
    assert.ok(await banner.evaluate(el => el.matches(':focus')), 'Keep focus outside the menu');

    await resize(769);
    for (const href of ['/projects/', '/writings/', '/about/']) {
      const parent = nav.locator(`:scope > ul > li > a[href="${href}"]`);
      await parent.focus();
      assert.ok(await parent.evaluate(link => {
        const box = link.nextElementSibling.getBoundingClientRect();
        return box.width > 0 && box.left >= 0 && box.right <= innerWidth;
      }), `Keep the ${href} dropdown inside the viewport`);
      if (size === 32 && href === '/projects/') await checkDropdownFocus(page, parent);
    }
    await first.focus();
    await page.evaluate(() => window.scrollTo({ top: 520, behavior: 'instant' }));
    await settleLayout(page);
    assert.ok(await first.evaluate(el => el.matches(':focus')));
    const y = await page.evaluate(() => scrollY);
    assert.ok(y > 0);
    await resize(768);
    assert.equal(await page.evaluate(() => scrollY), y);
    // The enlarged header has scrolled out of view. The ordinary one stays pinned.
    assert.equal(await toggle.evaluate(el => el.matches(':focus')), size === 16);
  }

  // The translated navigation and language switch share the row with Search and Theme.
  for (const locale of ['de', 'es']) {
    const url = `https://footer.test/${locale}/projects/`;
    const body = await read(`${locale}/projects/index.html`);
    await page.route(url, route => route.fulfill({ contentType: 'text/html', body }));
    await page.goto(url);
    for (const [size, gutter] of [[34, 'auto'], [36, 'stable'], [37, 'stable']]) {
      await resize(920);
      await page.evaluate(async ([size, gutter]) => {
        window.scrollTo({ top: 0, behavior: 'instant' });
        document.documentElement.style.fontSize = size + 'px';
        document.documentElement.style.scrollbarGutter = gutter;
        void document.body.offsetHeight;
        await document.fonts.ready;
      }, [size, gutter]);
      await settleLayout(page);
      assert.ok(await page.evaluate(() => [...document.fonts].some(font => font.status === 'loaded')));
      await page.locator('.lang-switch-toggle').focus();
      for (const selector of ['.okh-search-trigger', '.theme-toggle']) {
        await page.keyboard.press('Tab');
        await settleLayout(page);
        if (selector === '.okh-search-trigger') {
          // Stacking the controls moved focused Search above the visible area.
          await page.evaluate(() => window.scrollTo({ top: 28, behavior: 'instant' }));
          await settleLayout(page);
          await resize(769);
          assert.equal(await page.evaluate(() => scrollY), 28);
        }
        assert.ok(await page.locator(selector).evaluate(button => {
          const box = button.getBoundingClientRect();
          const root = document.documentElement;
          const right = Math.min(root.clientWidth, root.getBoundingClientRect().right);
          return button.matches(':focus-visible') && !scrollX && box.width >= 44 && box.height >= 44 &&
            box.left >= 5 && box.right <= right - 5 && box.top >= 5 && box.bottom <= innerHeight - 5 &&
            button.contains(document.elementFromPoint(box.x + box.width / 2, box.y + box.height / 2));
        }), `${locale} ${size}px: keep ${selector} fully visible after Tab`);
      }
    }
  }

  // A reserved scrollbar can tip a large label onto a second line.
  for (const [size, gutter] of [[32, 'auto'], [33, 'stable'], [34, 'stable']]) {
    await resize(769);
    await page.goto('https://footer.test/writings/');
    await page.evaluate(async ([size, gutter]) => {
      document.documentElement.style.fontSize = size + 'px';
      document.documentElement.style.scrollbarGutter = gutter;
      void document.body.offsetHeight;
      await document.fonts.ready;
    }, [size, gutter]);
    await settleLayout(page);
    assert.ok(await page.evaluate(() => [...document.fonts].some(font => font.status === 'loaded')));
    const projects = nav.locator(':scope > ul > li > a[href="/projects/"]');
    await projects.focus();
    await checkDropdownFocus(page, projects);
  }
}

async function checkFooterNavigation(page) {
  await page.setViewportSize({ width: 844, height: 847 });
  await page.goto('https://footer.test/writings/');
  await page.evaluate(async () => {
    document.documentElement.style.fontSize = '32px';
    void document.body.offsetHeight;
    await document.fonts.ready;
  });
  await settleLayout(page);
  const manifesto = page.locator('footer a[href="/manifesto/"]');
  await manifesto.focus();
  await settleLayout(page);
  // Put the preceding link behind the sticky header without hiding the current link.
  const universe = page.locator('footer a[href="/universe/"]');
  await universe.evaluate(link => {
    const header = document.querySelector('.site-header').getBoundingClientRect();
    window.scrollBy({ top: link.getBoundingClientRect().bottom - header.bottom + 1, behavior: 'instant' });
  });
  await settleLayout(page);
  await checkFocus(page, '/manifesto/');
  assert.ok(await universe.evaluate(link =>
    link.getBoundingClientRect().bottom <= document.querySelector('.site-header').getBoundingClientRect().bottom));
  await page.keyboard.press('Shift+Tab');
  await settleLayout(page);
  await checkFocus(page, '/universe/');

  const revealed = await page.evaluate(() => scrollY);
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, '/manifesto/');
  assert.equal(await page.evaluate(() => scrollY), revealed, 'Do not scroll a clear link');

  // A wider viewport can still clip the address when the reader enlarges text.
  await page.locator('footer a[href="/legal/"]').focus();
  await settleLayout(page);
  const mail = page.locator('footer a[href^="mailto:"]');
  await mail.evaluate(link => {
    window.scrollBy({ top: link.getBoundingClientRect().bottom - innerHeight - 2, behavior: 'instant' });
  });
  await settleLayout(page);
  await checkFocus(page, '/legal/');
  assert.ok(await mail.evaluate(link => link.getBoundingClientRect().bottom > innerHeight));
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, 'mailto:contact@overkillhill.com');

  // Search can open and close before the pending footer reveal runs.
  const before = await universe.evaluate(link => {
    const header = document.querySelector('.site-header').getBoundingClientRect();
    window.scrollBy({ top: link.getBoundingClientRect().top - header.bottom + 8, behavior: 'instant' });
    const y = scrollY;
    link.focus({ preventScroll: true });
    for (const key of ['/', 'Escape']) {
      link.dispatchEvent(new KeyboardEvent('keydown', { key, bubbles: true, cancelable: true }));
      const open = document.querySelector('.okh-search-overlay').dataset.open;
      if (open !== String(key === '/')) throw new Error('Unexpected Search state after ' + key);
    }
    return y;
  });
  await settleLayout(page);
  assert.ok(await universe.evaluate(link => link.matches(':focus-visible')));
  assert.equal(await page.evaluate(() => scrollY), before, 'Cancel pending scroll on Search return');
  await page.keyboard.press('Tab');
  await settleLayout(page);
  await checkFocus(page, '/manifesto/');
}

async function checkPageHeader() {
  const page = await browser.newPage({ viewport: { width: 360, height: 720 }, reducedMotion: 'reduce' });
  try {
    const html = await read('projects/index.html');
    const writings = await read('writings/index.html');
    const home = await read('index.html');
    const app = await read('assets/js/app.js');
    await page.route('**/*', route => {
      switch (new URL(route.request().url()).pathname) {
        case '/': return route.fulfill({ contentType: 'text/html', body: home });
        case '/projects/': return route.fulfill({ contentType: 'text/html', body: html });
        case '/writings/': return route.fulfill({ contentType: 'text/html', body: writings });
        case '/assets/css/theme.css': return route.fulfill({ contentType: 'text/css', body: css });
        case '/assets/js/app.js': return route.fulfill({ contentType: 'application/javascript', body: app });
        default: return route.abort();
      }
    });
    await page.goto('https://footer.test/projects/');
    const mail = page.locator('footer a[href^="mailto:"]');
    for (const size of [16, 32, 16]) {
      await page.evaluate(size => {
        document.activeElement.blur();
        window.scrollTo({ top: 0, behavior: 'instant' });
        document.documentElement.style.fontSize = size + 'px';
      }, size);
      // A pending font transition can make focus appear to land below the banner.
      await page.waitForFunction(size =>
        getComputedStyle(document.querySelector('footer a[href^="mailto:"]')).fontSize === size + 'px', size);
      await settleLayout(page);
      const controls = await page.locator('.site-header').evaluate(header => {
        const targets = header.querySelectorAll('.logo img, .lang-switch-toggle, .okh-search-trigger, .theme-toggle, .nav-toggle');
        return [...targets].map(el => {
          const rect = el.getBoundingClientRect();
          return rect.width >= 36 && rect.left >= 0 && rect.right <= innerWidth &&
            el.contains(document.elementFromPoint(rect.x + rect.width / 2, rect.y + rect.height / 2));
        });
      });
      assert.deepEqual(controls, [true, true, true, true, true]);
      await checkPhoneMenu(page, size);
      await mail.evaluate(link => link.focus());
      await checkFocus(page, 'mailto:contact@overkillhill.com');
      const headerBottom = await page.locator('.site-header').evaluate(el => el.getBoundingClientRect().bottom);
      if (size === 32) {
        assert.ok(headerBottom <= 0, 'Tall header must scroll away with the page');
        for (const height of [1150, 720]) {
          await page.setViewportSize({ width: 360, height });
          await settleLayout(page);
          await checkFocus(page, 'mailto:contact@overkillhill.com');
        }
        await checkWrappedMailTabOrder(page, mail);
      } else {
        assert.ok(headerBottom > 0, 'Keep ordinary phone navigation visible');
      }
    }
    for (const width of [667, 768, 769]) {
      await page.setViewportSize({ width, height: 375 });
      await page.evaluate(() => {
        window.scrollTo({ top: 0, behavior: 'instant' });
        document.documentElement.style.fontSize = '32px';
      });
      await settleLayout(page);
      await page.locator('a[href="#main"]').focus();
      await page.keyboard.press('Enter');
      assert.ok(await page.locator('main:focus').count());
      await page.keyboard.press('Tab');
      await settleLayout(page);
      assert.ok(await page.locator('main .hero-eyebrow a:focus').count());
      await checkFocus(page, '/#forge');
    }
    await checkLandscapeResize(page);
    await checkMenuPress(page);
    await checkNavCollapse(page);
    await checkFooterNavigation(page);
  } finally { await page.close(); }
}

try {
  await checkPageHeader();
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

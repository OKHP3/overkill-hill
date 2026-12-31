// Every published diagram must render, read clearly in both page themes, and
// carry a text alternative made of content rather than configuration.
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { after, before, test } from 'node:test';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const inventory = 'import runpy,json;from pathlib import Path;m=runpy.run_path("scripts/build-release.py");print(json.dumps([p.as_posix() for p in m["load_public_pages"](Path.cwd())]))';
const pages = JSON.parse(execFileSync(process.platform === 'win32' ? 'py' : 'python3', ['-c', inventory], { cwd: root, encoding: 'utf8' }))
  .filter(file => /<(?:div|pre)\b[^>]*class="(?:[^"]* )?mermaid(?: [^"]*)?"/.test(fs.readFileSync(path.join(root, file), 'utf8')));
const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
let server;
let browser;
let base;

before(async () => {
  server = http.createServer((request, response) => {
    let file = path.resolve(root, '.' + decodeURIComponent(new URL(request.url, 'http://localhost').pathname));
    if (file !== root && !file.startsWith(root + path.sep)) { response.writeHead(403).end(); return; }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    response.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
    try { response.end(fs.readFileSync(file)); } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  base = `http://127.0.0.1:${server.address().port}`;
  browser = await chromium.launch();
});
after(async () => {
  await browser?.close();
  await new Promise(resolve => server.close(resolve));
});

test('the release contains diagram pages', () => assert.ok(pages.length > 0));

for (const file of pages) {
  for (const theme of ['light', 'dark']) {
    test(`${file} diagrams are legible in ${theme}`, { concurrency: false }, async () => {
      const page = await browser.newPage({ viewport: { width: 1280, height: 900 }, colorScheme: theme, reducedMotion: 'reduce' });
      try {
        await page.route(url => url.origin !== base, route => route.abort());
        await page.goto(`${base}/${file}`, { waitUntil: 'domcontentloaded' });
        const sources = [...fs.readFileSync(path.join(root, file), 'utf8').matchAll(/<(div|pre)\b[^>]*class="(?:[^"]* )?mermaid(?: [^"]*)?"[^>]*>([\s\S]*?)<\/\1>/g)].map(match => match[2]);
        const diagrams = page.locator('.mermaid:not(svg)');
        const count = await diagrams.count();
        assert.ok(count > 0);
        for (let index = 0; index < count; index++) {
          const diagram = diagrams.nth(index);
          await diagram.scrollIntoViewIfNeeded();
          await page.waitForFunction(i => {
            const node = document.querySelectorAll('.mermaid:not(svg)')[i];
            return node.dataset.processed === 'true' && node.querySelector('svg');
          }, index, { timeout: 20000 });
          const result = await diagram.evaluate(inspect, file.startsWith('projects/') ? 4.5 : 3);
          const where = `${file} diagram ${index + 1}`;
          assert.equal(result.error, false, `${where} shows a Mermaid error graphic`);
          assert.ok(result.labels > 0, `${where} has no readable labels`);
          assert.deepEqual(result.faint, [], `${where} has labels that disappear into their background`);
          assert.ok(result.faintestLine === null || result.faintestLine >= 2,
            `${where} has connecting lines at ${result.faintestLine?.toFixed(1)}:1`);
          assert.ok(!/^\s*(?:flowchart|graph|mindmap)\b/m.test(sources[index]) || result.faintestLine !== null, `${where} has no lines to check`);
          assert.ok(!/<br/.test(sources[index]) || result.breaks !== 0, `${where} lost its authored line breaks`);
          assert.ok(result.name.length > 10, `${where} needs a text alternative`);
          assert.doesNotMatch(result.name, /#[0-9a-f]{6}\b|themeVariables|classic-dark|Diagram source is available|\bsubgraph\b|\bdirection [TBLR]{2}\b|-->|[\]}]\s*;/i,
            `${where} reads configuration or syntax aloud`);
        }
      } finally { await page.close(); }
    });
  }
}

// Diagrams keep their size on a phone and scroll instead of shrinking. Every
// contest entry does too, including the ones drawn thousands of pixels wide.
for (const file of pages.filter(name => /class="(?:diagram-block|diagram-embed-wrap)"/.test(fs.readFileSync(path.join(root, name), 'utf8')))) {
  test(`${file} diagram text keeps a readable size on a phone`, { concurrency: false }, async () => {
    const page = await browser.newPage({ viewport: { width: 390, height: 844 }, reducedMotion: 'reduce' });
    try {
      await page.route(url => url.origin !== base, route => route.abort());
      await page.goto(`${base}/${file}`, { waitUntil: 'domcontentloaded' });
      const diagrams = page.locator('.diagram-block .mermaid:not(svg), .diagram-embed-wrap .mermaid:not(svg)');
      for (let index = 0; index < await diagrams.count(); index++) {
        // Vertical only: Playwright's own helper would also move the panel sideways.
        await diagrams.nth(index).evaluate(node => window.scrollTo(0, node.getBoundingClientRect().top + scrollY - 120));
        await diagrams.nth(index).locator('svg .node, svg .mindmap-node').first().waitFor();
        const size = await diagrams.nth(index).evaluate(node => {
          const scale = node.querySelector('svg').getScreenCTM().a;
          return Math.min(...[...node.querySelectorAll('svg .nodeLabel, svg text')]
            .filter(label => label.textContent.trim())
            .map(label => parseFloat(getComputedStyle(label).fontSize) * scale));
        });
        if (await diagrams.nth(index).evaluate(node => Boolean(node.closest('.diagram-embed-wrap')))) {
          await page.waitForFunction(i => {
            const node = document.querySelectorAll('.diagram-block .mermaid:not(svg), .diagram-embed-wrap .mermaid:not(svg)')[i];
            const panel = node.closest('.diagram-embed-wrap').getBoundingClientRect();
            const boxes = [...node.querySelectorAll('g.node .nodeLabel')].map(label => label.getBoundingClientRect());
            const first = Math.min(...boxes.map(box => box.top));
            return boxes.some(box => box.top < first + 300 && box.left >= panel.left && box.right <= panel.right + 1);
          }, index, { timeout: 5000 }).catch(() => assert.fail(`${file} diagram ${index + 1} opens on empty space`));
        }
        assert.ok(size >= 9, `${file} diagram ${index + 1} text is ${size.toFixed(1)}px`);
      }
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${file} overflows the phone`);
      const mismatched = () => page.locator('.mermaid-scroll-wrap, .diagram-embed-wrap').evaluateAll(wraps => wraps
        .filter(wrap => (wrap.scrollWidth > wrap.clientWidth + 1) !== (getComputedStyle(wrap.previousElementSibling).display !== 'none'))
        .map(wrap => `${wrap.getAttribute('aria-label')}: ${wrap.scrollWidth} in ${wrap.clientWidth}`));
      for (const width of [390, 700, 859, 1023, 1024, 1100, 1440]) {
        await page.setViewportSize({ width, height: 844 });
        assert.deepEqual(await mismatched(), [], `${file} at ${width}px: a hint shows exactly when its panel scrolls`);
      }
      await page.setViewportSize({ width: 700, height: 900 });
      await page.emulateMedia({ media: 'print' });
      assert.deepEqual(await page.locator('.mermaid-scroll-wrap, .diagram-embed-wrap').evaluateAll(wraps => wraps
        .filter(wrap => wrap.scrollWidth > wrap.clientWidth + 1).map(wrap => wrap.getAttribute('aria-label'))), [], `${file} cuts diagrams off in print`);
    } finally { await page.close(); }
  });
}

// Contest entries keep their authors' colors, so they get the lower floor.
function inspect(node, floor) {
  const svg = node.querySelector('svg');
  const context = document.createElement('canvas').getContext('2d', { willReadFrequently: true });
  const rgba = color => {
    context.clearRect(0, 0, 1, 1);
    context.fillStyle = color;
    context.fillRect(0, 0, 1, 1);
    return [...context.getImageData(0, 0, 1, 1).data];
  };
  const solid = color => Boolean(color) && color !== 'none' && rgba(color)[3] > 127;
  const luminance = color => rgba(color).slice(0, 3)
    .map(value => (value /= 255) <= 0.04045 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4)
    .reduce((sum, value, i) => sum + value * [0.2126, 0.7152, 0.0722][i], 0);
  // Pages paint their base with a gradient, so fall back to the page token.
  const probe = document.body.appendChild(document.createElement('i'));
  probe.style.color = 'var(--color-bg)';
  let surface = getComputedStyle(probe).color;
  probe.remove();
  for (let element = node; element && element !== document.body; element = element.parentElement) {
    const { backgroundColor } = getComputedStyle(element);
    if (solid(backgroundColor)) { surface = backgroundColor; break; }
  }
  // Only closed boxes can sit behind a label. Edges, arrowheads and icons can't.
  const shapes = [...svg.querySelectorAll('rect, circle, ellipse, polygon, .node path, .mindmap-node path')]
    .filter(shape => solid(getComputedStyle(shape).fill))
    .map(shape => ({ shape, box: shape.getBoundingClientRect() }));
  const faint = [];
  let labels = 0;
  for (const label of svg.querySelectorAll('text, foreignObject div, foreignObject p, foreignObject span')) {
    // Innermost text carriers only, so each label counts once.
    if (![...label.childNodes].some(child => child.nodeType === 3 && child.textContent.trim())
      && !(label.tagName === 'text' && label.textContent.trim())) continue;
    const box = label.getBoundingClientRect();
    if (!box.width) continue;
    labels++;
    const x = box.x + box.width / 2;
    const y = box.y + box.height / 2;
    let behind = surface;
    for (const { shape, box: area } of shapes) {
      if (x >= area.left && x <= area.right && y >= area.top && y <= area.bottom) behind = getComputedStyle(shape).fill;
    }
    for (let element = label; element && element !== svg; element = element.parentElement) {
      const { backgroundColor } = getComputedStyle(element);
      if (solid(backgroundColor)) { behind = backgroundColor; break; }
    }
    const style = getComputedStyle(label.tagName === 'text' ? label.querySelector('tspan') || label : label);
    const front = label.tagName === 'text' ? style.fill : style.color;
    const [low, high] = [luminance(front), luminance(behind)].sort((a, b) => a - b);
    const ratio = (high + 0.05) / (low + 0.05);
    if (ratio < floor) faint.push(`${label.textContent.trim().slice(0, 40)} (${ratio.toFixed(1)}:1)`);
  }
  // Lines run across the open surface, where pale strokes vanish on a light page.
  const lines = [...svg.querySelectorAll('g.flowchart-link > path:not(.marker), path[class*="section-edge-"]')]
    .map(line => getComputedStyle(line).stroke).filter(solid)
    .map(stroke => [luminance(stroke), luminance(surface)].sort((a, b) => a - b))
    .map(([low, high]) => (high + 0.05) / (low + 0.05));
  const faintestLine = lines.length ? Math.min(...lines) : null;
  return { error: /Syntax error in/.test(svg.textContent) || Boolean(svg.querySelector('.error-text')),
    labels, faint, faintestLine,
    breaks: svg.querySelector('foreignObject') ? svg.querySelectorAll('foreignObject br').length : null,
    name: node.getAttribute('aria-label') || '' };
}

/**
 * Lighthouse scores and axe-core findings for a built release.
 *
 * This is a manual measurement, not a CI gate. It serves an already built release
 * directory on loopback with gzip, the way a static host would, and blocks every
 * other host. Scores therefore leave out Google Analytics, embedded apps and
 * real network distance. They are lab numbers, not visitor data.
 *
 * axe-core ships inside the pinned Lighthouse dependency, so nothing is added.
 *
 * Usage:
 *   python3 scripts/build-release.py --output .local/quality-release --commit "$(git rev-parse HEAD)"
 *   node scripts/measure-quality.mjs --release=.local/quality-release --output=.local/quality.json
 *
 * Options: --only=lighthouse|axe, --routes=/,/about/, --trials=3, --browser=/path/to/chromium
 */
import { createServer } from 'node:http';
import { existsSync, readdirSync, readFileSync, realpathSync, statSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { extname, join, resolve, sep } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { gzipSync } from 'node:zlib';

// One route for each page family. Every shipped route gets the axe pass.
export const TEMPLATE_ROUTES = [
  '/', '/fr/', '/writings/', '/writings/first-diagram-is-a-liar/', '/writings/bpmn-for-cookies/',
  '/projects/', '/projects/mermaid-theme-builder/', '/projects/murderbird-uncaged/', '/skillz-forge/',
  '/universe/', '/about/', '/contact/', '/legal/', '/search/',
];
const TYPES = {
  '.css': 'text/css; charset=utf-8', '.html': 'text/html; charset=utf-8', '.ico': 'image/x-icon',
  '.js': 'text/javascript; charset=utf-8', '.json': 'application/json', '.mjs': 'text/javascript; charset=utf-8',
  '.mp3': 'audio/mpeg', '.png': 'image/png', '.svg': 'image/svg+xml', '.txt': 'text/plain; charset=utf-8',
  '.webmanifest': 'application/manifest+json', '.webp': 'image/webp', '.woff2': 'font/woff2', '.xml': 'application/xml',
};
const COMPRESSED = new Set(['.css', '.html', '.js', '.json', '.mjs', '.svg', '.txt', '.webmanifest', '.xml']);

export function median(values) {
  const sorted = [...values].sort((a, b) => a - b);
  const middle = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[middle] : (sorted[middle - 1] + sorted[middle]) / 2;
}

/** Map a request path to a file inside root, or null when it leaves root or does not exist. */
export function resolveFile(root, pathname) {
  let decoded;
  try { decoded = decodeURIComponent(pathname); } catch { return null; }
  if (decoded.includes('\0')) return null;
  const file = resolve(root, `.${decoded.endsWith('/') ? `${decoded}index.html` : decoded}`);
  if (!file.startsWith(root + sep) || !existsSync(file) || !statSync(file).isFile()) return null;
  return realpathSync(file).startsWith(root + sep) ? file : null;
}

/** List the page routes a release holds, so an older release is measured by its own pages. */
export function releaseRoutes(root) {
  return readdirSync(root, { recursive: true }).map(file => file.split(sep).join('/')).filter(file => file.endsWith('.html'))
    .map(file => `/${file === 'index.html' || file.endsWith('/index.html') ? file.slice(0, -'index.html'.length) : file}`).sort();
}

/** Group axe results by theme, rule and element, and keep every page that shows each one. */
export function groupFindings(runs) {
  const groups = new Map();
  for (const run of runs) for (const violation of run.violations) for (const node of violation.nodes) {
    const key = `${run.theme} ${violation.id} ${node.target}`;
    if (!groups.has(key)) {
      groups.set(key, { theme: run.theme, rule: violation.id, impact: violation.impact, wcag: violation.wcag, target: node.target, detail: node.detail, seen: [] });
    }
    groups.get(key).seen.push(`${run.route} ${run.width}`);
  }
  return [...groups.values()].sort((a, b) => b.seen.length - a.seen.length || a.rule.localeCompare(b.rule));
}

function startServer(root) {
  const cache = new Map();
  const server = createServer((request, response) => {
    const found = resolveFile(root, new URL(request.url, 'http://localhost').pathname);
    const file = found ?? join(root, '404.html');
    if (!cache.has(file)) {
      const extension = extname(file);
      const bytes = readFileSync(file);
      const zipped = COMPRESSED.has(extension);
      cache.set(file, {
        body: zipped ? gzipSync(bytes) : bytes,
        headers: { 'content-type': TYPES[extension] ?? 'application/octet-stream', 'cache-control': 'max-age=600', ...(zipped && { 'content-encoding': 'gzip' }) },
      });
    }
    const { body, headers } = cache.get(file);
    response.writeHead(found ? 200 : 404, { ...headers, 'content-length': body.length });
    response.end(request.method === 'HEAD' ? undefined : body);
  });
  return new Promise(ready => server.listen(0, '127.0.0.1', () => ready(server)));
}

async function runLighthouse(base, routes, trials, executablePath) {
  const { default: lighthouse } = await import('lighthouse');
  const { launch } = await import(
    pathToFileURL(createRequire(import.meta.resolve('lighthouse')).resolve('chrome-launcher')).href);
  const pages = [];
  for (const route of routes) {
    const samples = [];
    for (let trial = 0; trial < trials; trial += 1) {
      const chrome = await launch({
        chromePath: executablePath,
        chromeFlags: ['--headless=new', '--no-sandbox', '--no-proxy-server', '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1'],
      });
      try {
        const { lhr } = await lighthouse(base + route, {
          port: chrome.port, output: 'json', logLevel: 'error',
          // A request blocked this way is not counted as a page error.
          blockedUrlPatterns: ['https://*'],
        });
        if (lhr.runtimeError) throw new Error(`${route}: ${lhr.runtimeError.message}`);
        const value = id => lhr.audits[id].numericValue;
        samples.push({
          scores: Object.fromEntries(Object.entries(lhr.categories).map(([id, category]) => [id, Math.round(category.score * 100)])),
          lcpMs: Math.round(value('largest-contentful-paint')), tbtMs: Math.round(value('total-blocking-time')),
          cls: Number(value('cumulative-layout-shift').toFixed(3)), bytes: value('total-byte-weight'),
          failed: Object.values(lhr.categories).flatMap(category => category.auditRefs)
            .filter(ref => ref.weight > 0 && lhr.audits[ref.id].score !== null && lhr.audits[ref.id].score < 0.9).map(ref => ref.id),
        });
      } finally { await chrome.kill(); }
    }
    const mid = pick => median(samples.map(pick));
    const page = {
      route, trials,
      scores: Object.fromEntries(Object.keys(samples[0].scores).map(id => [id, mid(sample => sample.scores[id])])),
      lcpMs: mid(sample => sample.lcpMs), tbtMs: mid(sample => sample.tbtMs), cls: mid(sample => sample.cls), bytes: mid(sample => sample.bytes),
      failed: [...new Set(samples.flatMap(sample => sample.failed))].sort(),
    };
    pages.push(page);
    console.log(route, JSON.stringify(page.scores), `LCP ${page.lcpMs} ms, TBT ${page.tbtMs} ms, CLS ${page.cls}, ${page.bytes} bytes`);
  }
  return pages;
}

async function runAxe(base, routes, executablePath) {
  const { chromium } = await import('playwright');
  const axe = readFileSync(createRequire(import.meta.resolve('lighthouse')).resolve('axe-core/axe.min.js'), 'utf8');
  const browser = await chromium.launch({ executablePath });
  const queue = routes.flatMap(route => ['light', 'dark'].flatMap(theme => [390, 1280].map(width => ({ route, theme, width }))));
  const runs = [];
  async function worker() {
    while (queue.length) {
      const next = queue.shift();
      // The page's own policy would block the injected scanner. CSP has its own suite.
      const context = await browser.newContext({ viewport: { width: next.width, height: 900 }, colorScheme: next.theme, reducedMotion: 'reduce', bypassCSP: true });
      try {
        const page = await context.newPage();
        await page.route('**/*', route => (route.request().url().startsWith(`${base}/`) ? route.continue() : route.abort()));
        const response = await page.goto(base + next.route, { waitUntil: 'load' });
        if (!response.ok()) throw new Error(`${next.route} returned ${response.status()}`);
        // Scroll once so reveal effects, lazy images and diagrams finish first.
        await page.evaluate(async () => {
          for (let y = 0; y < document.body.scrollHeight; y += 700) { scrollTo(0, y); await new Promise(done => setTimeout(done, 20)); }
          scrollTo(0, 0);
        });
        await page.waitForTimeout(700);
        await page.evaluate(axe);
        const result = await page.evaluate(async () => {
          const report = await globalThis.axe.run(document, { resultTypes: ['violations', 'incomplete'] });
          return {
            needsReview: report.incomplete.reduce((total, item) => total + item.nodes.length, 0),
            violations: report.violations.map(item => ({
              id: item.id, impact: item.impact, wcag: item.tags.some(tag => /^wcag\d/.test(tag)),
              nodes: item.nodes.map(node => ({ target: node.target.join(' '), detail: node.failureSummary.split('\n').slice(1).join(' ').trim() })),
            })),
          };
        });
        runs.push({ ...next, ...result });
      } finally { await context.close(); }
    }
  }
  try { await Promise.all([worker(), worker(), worker()]); } finally { await browser.close(); }
  const findings = groupFindings(runs);
  console.log(`axe: ${runs.length} runs over ${routes.length} routes, ${findings.length} distinct findings`);
  for (const item of findings) console.log(`${item.seen.length} runs | ${item.theme} | ${item.rule} | ${item.impact} | ${item.wcag ? 'WCAG' : 'advice'} | ${item.target} | first: ${item.seen[0]}`);
  return { runs: runs.length, routes: routes.length, needsReview: runs.reduce((total, run) => total + run.needsReview, 0), findings };
}

async function main() {
  const option = (name, fallback) => process.argv.find(value => value.startsWith(`--${name}=`))?.slice(name.length + 3) ?? fallback;
  const release = option('release');
  if (!release || !existsSync(join(release, '404.html'))) throw new Error('Pass --release=<directory built by scripts/build-release.py>');
  const root = realpathSync(release);
  const only = option('only');
  if (only && !['lighthouse', 'axe'].includes(only)) throw new Error('--only must be lighthouse or axe');
  const trials = Number(option('trials', '3'));
  if (!Number.isInteger(trials) || trials < 1 || trials > 9) throw new Error('--trials must be 1 to 9');
  const chosen = option('routes')?.split(',');
  const missing = (chosen ?? TEMPLATE_ROUTES).filter(route => !resolveFile(root, route));
  if (missing.length) throw new Error(`Not in this release: ${missing.join(', ')}`);
  const { chromium } = await import('playwright');
  const executablePath = option('browser', chromium.executablePath());
  const manifest = JSON.parse(readFileSync(join(root, 'assets/audit/release-manifest.json'), 'utf8'));
  const server = await startServer(root);
  const base = `http://127.0.0.1:${server.address().port}`;
  const report = { schema: 'quality-measurement/v1', measuredAt: new Date().toISOString(), commit: manifest.commit };
  try {
    if (only !== 'axe') report.lighthouse = await runLighthouse(base, chosen ?? TEMPLATE_ROUTES, trials, executablePath);
    if (only !== 'lighthouse') report.axe = await runAxe(base, chosen ?? releaseRoutes(root), executablePath);
  } finally { server.close(); server.closeAllConnections(); }
  if (option('output')) writeFileSync(option('output'), `${JSON.stringify(report, null, 2)}\n`);
}

if (process.argv[1] && realpathSync(process.argv[1]) === fileURLToPath(import.meta.url)) await main();

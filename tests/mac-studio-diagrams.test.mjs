import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { test } from 'node:test';
import { chromium } from 'playwright';

const root = path.resolve(import.meta.dirname, '..');
const pagePath = 'projects/mac-studio-local-ai-workbench/index.html';
const baseline = process.env.MAC_DIAGRAM_BASELINE_REVISION && execFileSync(
  'git', ['show', `${process.env.MAC_DIAGRAM_BASELINE_REVISION}:${pagePath}`], { cwd: root });

test('Mac Studio token routing renders the authored seven-node graph', async () => {
  const server = http.createServer((request, response) => {
    const url = new URL(request.url, 'http://localhost');
    let file = path.resolve(root, '.' + decodeURIComponent(url.pathname));
    if (!file.startsWith(root + path.sep)) { response.writeHead(403).end(); return; }
    if (fs.existsSync(file) && fs.statSync(file).isDirectory()) file = path.join(file, 'index.html');
    const types = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.mjs': 'text/javascript', '.json': 'application/json', '.svg': 'image/svg+xml', '.woff2': 'font/woff2' };
    try {
      response.setHeader('Content-Type', types[path.extname(file)] || 'application/octet-stream');
      let payload = baseline && file === path.join(root, pagePath) ? baseline : fs.readFileSync(file);
      if (process.env.MAC_DIAGRAM_FAULT === 'syntax' && file === path.join(root, pagePath)) {
        payload = payload.toString().replace('flowchart TD', 'flowchart ?');
      }
      response.end(payload);
    } catch { response.writeHead(404).end(); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch();
    const page = await browser.newPage();
    const warnings = [];
    page.on('console', message => {
      if (message.type() === 'warning') warnings.push(message.text());
    });
    await page.goto(`http://127.0.0.1:${server.address().port}/projects/mac-studio-local-ai-workbench/#how-its-built`);
    const diagram = page.locator('#how-its-built .mermaid').first();
    // Mermaid inserts a temporary SVG before layout finishes. Wait for either
    // the authored graph or its error graphic rather than that partial SVG.
    await page.waitForFunction(() => {
      const node = document.querySelector('#how-its-built .mermaid');
      const svg = node.querySelector(':scope > svg');
      return node.querySelector('.error-text') ||
        (svg?.querySelectorAll('g.node').length === 7 && svg.querySelectorAll('path.flowchart-link').length === 9);
    });
    const errors = await diagram.locator('.error-text').allTextContents();
    assert.deepEqual(errors, [], JSON.stringify(warnings));
    const svg = diagram.locator(':scope > svg');
    assert.equal(await svg.count(), 1, 'Expected one installed token routing diagram');
    const nodes = {
      A: 'Input surfaces', B: 'Token router', C: 'Ollama', D: 'LM Studio',
      E: 'mlx-lm', F: 'Cloud frontier', G: 'Output',
    };
    assert.equal(await svg.locator('g.node').count(), Object.keys(nodes).length);
    for (const [id, label] of Object.entries(nodes)) {
      // The renderer prefixes node IDs with a per-render diagram ID.
      const labels = await svg.locator(`g.node[id*="-flowchart-${id}-"] .nodeLabel`).allTextContents();
      assert.ok(labels.length === 1 && labels[0].includes(label), `expected node ${id} to identify ${label}`);
    }
    const edges = await svg.locator('path.flowchart-link').evaluateAll(paths =>
      paths.map(edge => ({
        id: edge.getAttribute('data-id'),
        directed: edge.getAttribute('marker-end')?.includes('pointEnd') ?? false,
        length: edge.getTotalLength(),
      })));
    for (const edge of edges) {
      assert.ok(edge.directed && edge.length > 0, `expected a directed path for ${edge.id}`);
    }
    assert.deepEqual(edges.map(edge => edge.id).sort(), [
      'L_A_B_0', 'L_B_C_0', 'L_B_D_0', 'L_B_E_0', 'L_B_F_0',
      'L_C_G_0', 'L_D_G_0', 'L_E_G_0', 'L_F_G_0',
    ], 'Every model must route to Output');
    const tiers = await svg.locator('.edgeLabel [data-id]').evaluateAll(labels =>
      labels.map(label => [label.getAttribute('data-id'), label.textContent.trim()])
        .filter(([, text]) => text).sort());
    assert.deepEqual(tiers, [
      ['L_B_C_0', 'Zero-cost tier'],
      ['L_B_D_0', 'Zero-cost tier'],
      ['L_B_E_0', 'Zero-cost tier'],
      ['L_B_F_0', 'Precision tier'],
    ], 'Only the cloud route uses the precision tier');
  } finally {
    await browser?.close();
    await new Promise(resolve => server.close(resolve));
  }
});

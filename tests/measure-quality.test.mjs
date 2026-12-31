import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import test from 'node:test';
import { groupFindings, median, releaseRoutes, resolveFile } from '../scripts/measure-quality.mjs';

test('median handles odd and even sample counts without reordering the input', () => {
  const samples = [9, 1, 5];
  assert.equal(median(samples), 5);
  assert.deepEqual(samples, [9, 1, 5]);
  assert.equal(median([4, 2]), 3);
});

test('findings stay separate by theme and keep every page they appear on', () => {
  const violation = { id: 'color-contrast', impact: 'serious', wcag: true, nodes: [{ target: '.label', detail: '3.46' }] };
  const findings = groupFindings([
    { route: '/', theme: 'light', width: 390, violations: [violation] },
    { route: '/about/', theme: 'light', width: 390, violations: [violation] },
    { route: '/', theme: 'dark', width: 390, violations: [violation] },
    { route: '/legal/', theme: 'dark', width: 390, violations: [] },
  ]);
  assert.deepEqual(findings.map(({ theme, seen }) => [theme, seen]), [['light', ['/ 390', '/about/ 390']], ['dark', ['/ 390']]]);
});

test('the measurement server serves only files inside the release', t => {
  const parent = mkdtempSync(join(tmpdir(), 'measure-quality-'));
  t.after(() => rmSync(parent, { recursive: true, force: true }));
  const root = join(parent, 'release');
  mkdirSync(join(root, 'about'), { recursive: true });
  writeFileSync(join(root, 'about/index.html'), 'about');
  writeFileSync(join(parent, 'secret.txt'), 'secret');
  assert.equal(resolveFile(root, '/about/'), join(root, 'about/index.html'));
  for (const path of ['/about', '/missing/', '/../secret.txt', '/%2e%2e/secret.txt', '/%00', '/%E0%A4%A']) {
    assert.equal(resolveFile(root, path), null, path);
  }
  if (process.platform !== 'win32') {
    symlinkSync(join(parent, 'secret.txt'), join(root, 'link.txt'));
    assert.equal(resolveFile(root, '/link.txt'), null);
  }
});

test('routes come from the release that is measured', t => {
  const root = mkdtempSync(join(tmpdir(), 'measure-quality-'));
  t.after(() => rmSync(root, { recursive: true, force: true }));
  mkdirSync(join(root, 'about'));
  for (const file of ['index.html', '404.html', 'about/index.html', 'robots.txt']) writeFileSync(join(root, file), '');
  assert.deepEqual(releaseRoutes(root), ['/', '/404.html', '/about/']);
});

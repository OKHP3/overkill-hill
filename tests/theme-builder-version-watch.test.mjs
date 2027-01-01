import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import {
  MARKER, PAGE, appVersion, isBehind, issueText, pageVersion, watch,
} from '../scripts/theme-builder-version-watch.mjs';

const html = (version) => `<h2>v${version}: Shipped Dec 2026</h2>`;

function fake(app, open = []) {
  const calls = [];
  const record = (name) => async (args) => { calls.push([name, args]); };
  return {
    calls,
    github: {
      paginate: async (_method, args) => { calls.push(['list', args]); return open; },
      rest: {
        repos: {
          getContent: async () => ({
            data: { content: Buffer.from(JSON.stringify({ version: app })).toString('base64') },
          }),
        },
        issues: {
          listForRepo: null, create: record('create'), update: record('update'), createComment: record('comment'),
        },
      },
    },
    context: { repo: { owner: 'o', repo: 'r' } },
    core: { info() {} },
  };
}
const writes = (f) => f.calls.filter(([name]) => name !== 'list').map(([name]) => name);

test('reads the version from the real project page', async () => {
  assert.match(pageVersion(await readFile(PAGE, 'utf8')), /^\d+\.\d+\.\d+$/);
});

test('fails loudly when a version cannot be read', () => {
  assert.throws(() => pageVersion('<p>no version</p>'), /found 0/);
  assert.throws(() => pageVersion(html('1.0.0') + html('1.0.1')), /found 2/);
  assert.throws(() => appVersion('{}'), /not plain/);
  assert.throws(() => appVersion('{"version":"1.0.0-beta.1"}'), /not plain/);
});

test('compares version parts as numbers', () => {
  assert.equal(isBehind('0.9.0', '0.17.0'), true);
  assert.equal(isBehind('0.17.0', '0.17.0'), false);
  assert.equal(isBehind('1.0.0', '0.17.9'), false);
  assert.equal(isBehind('0.17.0', '0.17.1'), true);
});

test('opens one issue when the app is newer', async () => {
  const f = fake('0.18.0');
  assert.equal(await watch({ ...f, html: html('0.17.0') }), 'opened');
  assert.deepEqual(writes(f), ['create']);
  const created = f.calls.at(-1)[1];
  assert.match(created.title, /v0\.18\.0.*v0\.17\.0/);
  assert.ok(created.body.startsWith(MARKER));
  assert.equal(f.calls[0][1].creator, 'github-actions[bot]');
});

test('leaves an accurate issue alone and refreshes an outdated one', async () => {
  const issue = { number: 7, ...issueText('0.17.0', '0.18.0') };
  const same = fake('0.18.0', [issue]);
  assert.equal(await watch({ ...same, html: html('0.17.0') }), 'unchanged');
  assert.deepEqual(writes(same), []);
  const newer = fake('0.19.0', [issue]);
  assert.equal(await watch({ ...newer, html: html('0.17.0') }), 'updated');
  assert.deepEqual(writes(newer), ['update']);
});

test('opens nothing when versions match, and closes its issue', async () => {
  const quiet = fake('0.17.0');
  assert.equal(await watch({ ...quiet, html: html('0.17.0') }), 'current');
  assert.deepEqual(writes(quiet), []);
  const done = fake('0.18.0', [{ number: 7, ...issueText('0.17.0', '0.18.0') }]);
  assert.equal(await watch({ ...done, html: html('0.18.0') }), 'closed');
  assert.deepEqual(writes(done), ['comment', 'update']);
  assert.equal(done.calls.at(-1)[1].state, 'closed');
});

test('ignores pull requests and unrelated issues', async () => {
  const f = fake('0.17.0', [{ number: 1, pull_request: {}, body: MARKER }, { number: 2, body: null }]);
  assert.equal(await watch({ ...f, html: html('0.17.0') }), 'current');
  assert.deepEqual(writes(f), []);
});

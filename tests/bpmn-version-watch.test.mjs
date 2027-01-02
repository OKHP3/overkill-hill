import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import { MARKER, PAGE, issueText, npmVersion, pageVersion, watch } from '../scripts/bpmn-version-watch.mjs';

const html = (version, facts = version) => `<p>The playground runs version ${version} of it. Use 0.1.1 for Mermaid 12.4.1.</p>
<li>Version ${version} is a Mermaid 13 diagram plugin.</li> <span>Playground ${facts} · Mermaid 13</span>`;
const npm = (version, ok = true) => async () => ({ ok, status: ok ? 200 : 503, json: async () => ({ version }) });

function fake(plugin, open = []) {
  const calls = [];
  const record = (name) => async (args) => { calls.push([name, args]); };
  return {
    calls,
    get: npm(plugin),
    github: {
      paginate: async (_method, args) => { calls.push(['list', args]); return open; },
      rest: { issues: { listForRepo: null, create: record('create'), update: record('update'), createComment: record('comment') } },
    },
    context: { repo: { owner: 'o', repo: 'r' } },
    core: { info() {} },
  };
}
const writes = (f) => f.calls.filter(([name]) => name !== 'list').map(([name]) => name);

test('reads one version from the real project page', async () => {
  assert.match(pageVersion(await readFile(PAGE, 'utf8')), /^\d+\.\d+\.\d+$/);
});

test('fails loudly when a place was forgotten, or its wording changed', () => {
  assert.throws(() => pageVersion(html('0.4.2', '0.4.1')), /project facts: 0\.4\.1/);
  assert.throws(() => pageVersion(html('0.4.1').replace('Playground 0.4.1 ·', '')), /project facts: nothing/);
});

test('fails loudly when npm does not answer with a plain version', async () => {
  await assert.rejects(npmVersion(npm('0.4.1', false)), /503/);
  await assert.rejects(npmVersion(npm('1.0.0-beta.1')), /not plain/);
});

test('opens one issue when npm is newer', async () => {
  const f = fake('0.5.0');
  assert.equal(await watch({ ...f, html: html('0.4.1') }), 'opened');
  assert.deepEqual(writes(f), ['create']);
  const created = f.calls.at(-1)[1];
  assert.match(created.title, /v0\.5\.0.*v0\.4\.1/);
  assert.ok(created.body.startsWith(MARKER));
});

test('leaves an accurate issue alone and refreshes an outdated one', async () => {
  const issue = { number: 7, ...issueText('0.4.1', '0.5.0') };
  const same = fake('0.5.0', [issue]);
  assert.equal(await watch({ ...same, html: html('0.4.1') }), 'unchanged');
  assert.deepEqual(writes(same), []);
  const newer = fake('0.5.1', [issue]);
  assert.equal(await watch({ ...newer, html: html('0.4.1') }), 'updated');
  assert.deepEqual(writes(newer), ['update']);
});

test('opens nothing when versions match, and closes its issue', async () => {
  const quiet = fake('0.4.1', [{ number: 1, pull_request: {}, body: MARKER }, { number: 2, body: null }]);
  assert.equal(await watch({ ...quiet, html: html('0.4.1') }), 'current');
  assert.deepEqual(writes(quiet), []);
  const done = fake('0.5.0', [{ number: 7, ...issueText('0.4.1', '0.5.0') }]);
  assert.equal(await watch({ ...done, html: html('0.5.0') }), 'closed');
  assert.deepEqual(writes(done), ['comment', 'update']);
  assert.equal(done.calls.at(-1)[1].state, 'closed');
});

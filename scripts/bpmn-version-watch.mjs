// Opens one issue when the BPMN for Mermaid project page names an older plugin
// version than npm has, and closes it once the page catches up.
// Run by .github/workflows/bpmn-version-watch.yml. By hand: node scripts/bpmn-version-watch.mjs
import { readFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import { isBehind } from './theme-builder-version-watch.mjs';

export const MARKER = '<!-- bpmn-version-watch -->';
export const LATEST = 'https://registry.npmjs.org/@okhp3%2Fmermaid-diagram-bpmn/latest';
export const PAGE = new URL('../projects/bpmn-for-mermaid/index.html', import.meta.url);

const PLAIN = /^\d+\.\d+\.\d+$/;
// The places that name the current version. Older versions in the text, such as "0.1.1 is for Mermaid 12.4.1", stay.
export const PLACES = {
  'status box, playground': /The playground runs version (\d+\.\d+\.\d+) of/g,
  'status box, plugin': /Version (\d+\.\d+\.\d+) is a Mermaid \d+ diagram plugin/g,
  'project facts': /Playground (\d+\.\d+\.\d+) ·/g,
};

export function pageVersion(html) {
  const found = Object.entries(PLACES).map(([place, pattern]) => [place, [...html.matchAll(pattern)].map((match) => match[1])]);
  const versions = new Set(found.flatMap(([, list]) => list));
  if (versions.size !== 1 || found.some(([, list]) => list.length !== 1)) {
    throw new Error(`Expected the same version once in each place. Found: ${found.map(([place, list]) => `${place}: ${list.join(', ') || 'nothing'}`).join('; ')}.`);
  }
  return [...versions][0];
}

export async function npmVersion(get = fetch) {
  const response = await get(LATEST, { signal: AbortSignal.timeout(30_000) });
  if (!response.ok) throw new Error(`npm answered ${response.status}`);
  const { version } = await response.json();
  if (!PLAIN.test(version ?? '')) throw new Error(`The version on npm is not plain X.Y.Z: ${version}`);
  return version;
}

export function issueText(page, plugin) {
  return {
    title: `BPMN page is behind npm: plugin v${plugin} is out, the page says v${page}`,
    body: [
      MARKER,
      'The daily BPMN Version Watch found that the project page names an older plugin version than npm has.',
      '',
      `- [Project page](https://overkillhill.com/projects/bpmn-for-mermaid/): **v${page}**`,
      `- [npm](https://www.npmjs.com/package/@okhp3/mermaid-diagram-bpmn): **v${plugin}**`,
      '',
      'To fix it:',
      '1. Read the [changelog](https://github.com/OKHP3/mermaid-diagram-bpmn/blob/main/CHANGELOG.md) since the page\'s version.',
      `2. Update the version in \`site-src/pages/projects/bpmn-for-mermaid/index.main.html\`, in these places: ${Object.keys(PLACES).join('; ')}.`,
      '3. If more than the last number changed, also check the syntax note, the progress list and the "v0.x process-map" fact.',
      '4. Run `python3 scripts/build-site.py` and `python3 scripts/build-search-index.py`, then `python3 scripts/validate-site.py`.',
      '',
      'This issue closes itself once the page catches up. Closing it by hand brings a new one the next day.',
    ].join('\n'),
  };
}

export async function watch({ github, context, core, html, get }) {
  const page = pageVersion(html ?? await readFile(PAGE, 'utf8'));
  const plugin = await npmVersion(get);
  const behind = isBehind(page, plugin);
  core.info(`Page: v${page}. npm: v${plugin}. Behind: ${behind}.`);

  const { owner, repo } = context.repo;
  const open = await github.paginate(github.rest.issues.listForRepo, {
    owner, repo, state: 'open', creator: 'github-actions[bot]', per_page: 100,
  });
  const match = open.find((issue) => !issue.pull_request && issue.body?.includes(MARKER));

  if (behind) {
    const text = issueText(page, plugin);
    if (!match) {
      await github.rest.issues.create({ owner, repo, ...text });
      return 'opened';
    }
    if (match.title === text.title) return 'unchanged';
    await github.rest.issues.update({ owner, repo, issue_number: match.number, ...text });
    return 'updated';
  }
  if (!match) return 'current';
  await github.rest.issues.createComment({
    owner, repo, issue_number: match.number,
    body: `The page now says v${page}, and npm has v${plugin}. Closing.`,
  });
  await github.rest.issues.update({ owner, repo, issue_number: match.number, state: 'closed' });
  return 'closed';
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const [page, plugin] = [pageVersion(await readFile(PAGE, 'utf8')), await npmVersion()];
  console.log(`Page: v${page}. npm: v${plugin}. ${isBehind(page, plugin) ? 'The page is behind.' : 'The page is up to date.'}`);
}

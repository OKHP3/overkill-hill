// Opens one issue when the Theme Builder project page names an older version
// than the app, and closes it once the page catches up.
// Run by .github/workflows/theme-builder-version-watch.yml.
import { readFile } from 'node:fs/promises';

export const MARKER = '<!-- theme-builder-version-watch -->';
export const APP = { owner: 'OKHP3', repo: 'mermaid-theme-builder', path: 'package.json', ref: 'main' };
export const PAGE = new URL('../projects/mermaid-theme-builder/index.html', import.meta.url);

const PLAIN = /^\d+\.\d+\.\d+$/;

export function pageVersion(html) {
  const found = [...html.matchAll(/<h2>v(\d+\.\d+\.\d+): Shipped /g)];
  if (found.length !== 1) {
    throw new Error(`Expected one shipped version heading on the project page, found ${found.length}.`);
  }
  return found[0][1];
}

export function appVersion(packageJson) {
  const { version } = JSON.parse(packageJson);
  if (!PLAIN.test(version ?? '')) throw new Error(`The app's version is not plain X.Y.Z: ${version}`);
  return version;
}

export function isBehind(page, app) {
  const [a, b] = [page, app].map((value) => value.split('.').map(Number));
  const index = a.findIndex((part, i) => part !== b[i]);
  return index !== -1 && a[index] < b[index];
}

export function issueText(page, app) {
  return {
    title: `Theme Builder page is behind the app: v${app} is out, the page says v${page}`,
    body: [
      MARKER,
      'The daily Theme Builder Version Watch found that the project page names an older version than the app.',
      '',
      `- [Project page](https://overkillhill.com/projects/mermaid-theme-builder/): **v${page}**`,
      `- [App, main branch](https://github.com/OKHP3/mermaid-theme-builder/blob/main/CHANGELOG.md): **v${app}**`,
      '',
      'To fix it:',
      '1. Read the changelog entries since the page\'s version, and update '
        + '`site-src/pages/projects/mermaid-theme-builder/index.main.html`.',
      '2. Update `VERSION_CONFIG` in `scripts/check-mtb-version.py`, `site-src/project-status.json`, the regional '
        + 'status records under `i18n/pilot/` and `replit.md`.',
      '3. Run `python3 scripts/build-site.py`, then `python3 scripts/validate-site.py`.',
      '4. Leave the installation examples on the newest Git tag, which can be older than the app.',
      '',
      'This issue closes itself once the page catches up.',
    ].join('\n'),
  };
}

export async function watch({ github, context, core, html }) {
  const page = pageVersion(html ?? await readFile(PAGE, 'utf8'));
  const { data } = await github.rest.repos.getContent(APP);
  const app = appVersion(Buffer.from(data.content, 'base64').toString('utf8'));
  const behind = isBehind(page, app);
  core.info(`Page: v${page}. App: v${app}. Behind: ${behind}.`);

  const { owner, repo } = context.repo;
  const open = await github.paginate(github.rest.issues.listForRepo, {
    owner, repo, state: 'open', creator: 'github-actions[bot]', per_page: 100,
  });
  const match = open.find((issue) => !issue.pull_request && issue.body?.includes(MARKER));

  if (behind) {
    const text = issueText(page, app);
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
    body: `The page now says v${page}, and the app is at v${app}. Closing.`,
  });
  await github.rest.issues.update({ owner, repo, issue_number: match.number, state: 'closed' });
  return 'closed';
}

# QA tool coverage map

Measured December 31, 2026, at `ef080c3e`. For each active script this lists the
standard tool that covers similar ground, and whether to switch.

**Result.** Keep the custom checks. Most of them test this site's own rules,
which no standard tool knows. One standard tool finds real faults the custom
checks on `main` miss: axe-core. Pull request 419 fixes most of them and adds a
contrast gate of its own, so run axe by hand as a second opinion instead of
adding another slow CI step.

## Where a standard tool overlaps

| Check | Standard tool | Verdict |
| --- | --- | --- |
| `accessibility-qa.mjs` | axe-core | Keep, and run axe by hand. The script checks ARIA values and diagram text on every page, which axe also covers, plus keyboard paths, the skip link and reduced motion, which axe can't. It does not measure contrast. |
| `assets/scripts/check-contrast.py` | axe-core | Keep, and run axe by hand. The script checks a fixed list of color pairs. axe reads the colors a page really shows, and found failures on 67 of 68 pages. Pull request 419 adds `tests/reader-access.test.mjs`, which measures shown colors in CI. |
| `screen-reader-tree-audit.mjs` | axe-core | Keep, manual. It reads Chromium's computed tree, and only its unit tests run in CI. |
| `check-links.py` | lychee | Keep. It also compares links with the sitemap and the noindex list. lychee would help only for external links, which the site checks for one article today. |
| `validate-site.py`, `audit-site.py` | html-validate | Keep. An HTML linter could take over duplicate titles, headings and missing alt text. It can't check brand rules, release dates, social cards, Mermaid pins or JSON-LD agreement. |
| `check-performance-budget.py` | Lighthouse | Keep. Byte counts give the same answer every run. Lighthouse timings do not. |
| `measure-page-costs.mjs`, `measure-baseline.mjs` | Lighthouse | Keep for past comparisons. Use `measure-quality.mjs` for new scores. |
| `phone-overflow-qa.mjs`, `responsive-qa.mjs` | None | Keep. Lighthouse no longer reports content wider than the screen as a scored audit. |
| `generate-atom-feed.py` | Any feed generator | Keep. It reads the same article sources as the pages. |
| `technology-inventory.py` | Dependabot | Keep both. Dependabot can't see vendored Mermaid or pins in config files. |
| `build-site.py` | Eleventy | Settled in [ADR 0002](adr/0002-eleventy-static-site-build-layer.md): proposed, not adopted. |

## No standard tool for these

| Group | Scripts |
| --- | --- |
| Security policy | `csp.py`, `generate-csp.py`, `check-csp.py`, `csp-qa.mjs` |
| Release and live site | `build-release.py`, `verify-live-edge.py`, `write-actions-summary.py`, `public_page_boundary.py` |
| Shared files across three sites | `sync-foundation-files.py`, `record-foundation-release.py`, `check-foundation-pr-freshness.py`, `generate-theme-controls.py` |
| Generated content | `build-search-index.py`, `sync-universe-map.py`, `cache-bust.py`, `project-status.py`, `check-project-status.py` |
| Languages | `check-locale-links.py`, `check-i18n-release.py`, `check-regional-drafts.py`, `build-locale-drafts.py` |
| Voice and brand | `lint-voice.py`, `check-banner.py`, `check-mtb-version.py`, `check-stack-conformance.py` |
| Page behavior | `toc-follow-qa.mjs`, theme-control, reveal, footer and BrandGuard browser tests |
| MurderBird delivery files | `build-murderbird-*`, `murderbird-integration-qa.mjs`, `render-murderbird-first-choice.py` |
| Shared code and local servers | `article_release.py`, `brand_theme.py`, `regional-source-provenance.py`, `release-qa-inventory.mjs`, `sitemap_xml.py`, `serve-site.py`, `generate-actions-summary-fixtures.py`, `check-duplicate-test-definitions.py`, `post-merge.sh`, and the `test-*.py` self-tests |
| Builders and one-time tools | `build-etch-webp.py`, `check-etch-parity.mjs`, `build-replit-release.py`, `strip-google-fonts-links.py`, `build-phone-proposals.py`, `serve-phone-proposals.py`, `phone-proposals-qa.mjs` |

## Measured baseline

`scripts/measure-quality.mjs` produced these numbers from the built release. It
runs on loopback with gzip and blocks every other host, so Google Analytics,
embedded apps and network distance are left out. These are lab numbers from one
machine, not visitor data.

Lighthouse 13.9.1, phone profile, median of three runs:

| Page | Speed | Accessibility | Best practices | SEO | LCP, ms | CLS | Transfer, KB |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `/` | 100 | 96 | 100 | 100 | 1,203 | 0.015 | 2,173 |
| `/fr/` | 99 | 96 | 100 | 100 | 1,951 | 0.034 | 282 |
| `/writings/` | 99 | 96 | 100 | 100 | 1,201 | 0.058 | 231 |
| `/writings/first-diagram-is-a-liar/` | 97 | 95 | 100 | 100 | 1,502 | 0.001 | 290 |
| `/writings/bpmn-for-cookies/` | 100 | 94 | 100 | 100 | 1,201 | 0.001 | 254 |
| `/projects/` | 100 | 96 | 100 | 100 | 1,201 | 0.035 | 369 |
| `/projects/mermaid-theme-builder/` | 100 | 89 | 100 | 100 | 1,351 | 0.034 | 249 |
| `/projects/murderbird-uncaged/` | 100 | 93 | 100 | 100 | 1,201 | 0.034 | 731 |
| `/skillz-forge/` | 98 | 89 | 100 | 100 | 1,442 | 0 | 249 |
| `/universe/` | 100 | 96 | 100 | 100 | 1,201 | 0 | 431 |
| `/about/` | 100 | 96 | 100 | 100 | 1,201 | 0.035 | 347 |
| `/contact/` | 99 | 96 | 100 | 100 | 2,101 | 0.034 | 287 |
| `/legal/` | 99 | 96 | 100 | 100 | 2,101 | 0 | 282 |
| `/search/` | 100 | 95 | 100 | 69 | 1,201 | 0.032 | 269 |

`/search/` is marked noindex on purpose, which is its only SEO deduction.

axe-core 4.14.1, all 68 shipped pages, light and dark, 390 and 1280 pixels wide:

| Rule | Main, faults | Main, pages | With PR 419, faults | With PR 419, pages |
| --- | --- | --- | --- | --- |
| `color-contrast` | 493 | 67 | 0 | 0 |
| `link-in-text-block` | 22 | 4 | 0 | 0 |
| `scrollable-region-focusable` | 20 | 6 | 0 | 0 |
| `label-content-name-mismatch` | 18 | 68 | 16 | 1 |
| `heading-order` | 14 | 11 | 14 | 11 |
| `svg-img-alt` | 8 | 9 | 8 | 9 |
| `empty-table-header` | 4 | 2 | 0 | 0 |
| `landmark-unique` | 2 | 2 | 0 | 0 |

A fault is one rule on one element pattern in one theme: 581 on `main`, 38 with
pull request 419 at `a49e2ab5`. axe also listed about 21,000 checks on `main` it could not
decide by itself, such as text over a gradient. Those are not counted here.

The largest group pull request 419 leaves is on the Universe map, whose links have spoken
names that differ from their labels. Two other rules need judgment before anyone edits a page. `svg-img-alt` flags drawings whose
parent already carries the text alternative. `heading-order` is advice, not a
WCAG failure.

## Where the CI time goes

One validation run took 872 to 1,118 seconds across 25 publishing runs, with a
median of 1,047. The job was stopped at 1,200 seconds, and each push to `main` ran it
twice. Pull request 420 runs it once and took 840 seconds on its first run.

| Step | Before, seconds | After, seconds | What changed |
| --- | --- | --- | --- |
| BrandGuard fonts | 296 | 164 | Runs two cases at once in each browser engine |
| CSP fixture regressions | 128 | 123 | Nothing. Starts a new browser for each case |
| Phone overflow, responsive and sidebar | 126 | 120 | Nothing. Three suites, one after another |
| Search and embedded apps | 92 | 88 | Nothing |
| Live-edge unit tests | 74 | 5 | Rescanned the same vendored files in every case, now once |
| Route-wide CSP | 70 | 67 | Nothing |

Each column is a single run, so a few seconds either way is normal.

Those times are from the single job used until January 1, 2027. The slow browser
suites now run side by side in four groups, next to the static checks. The first
fully passing run took just under five minutes. The required check, "Validate site HTML, links, and structure", is a
short last job that reads the result of each one and fails unless all of them
succeeded.

Keep `if: always()` on that last job, and keep it reading every result. A job
that merely `needs` the others is skipped when one fails. [GitHub reports a skipped job as "Success"](https://docs.github.com/en/pull-requests/how-tos/merge-and-close-pull-requests/troubleshooting-required-status-checks),
so a failure could let a merge through. `tests/test-ci-concurrency.py` checks both.

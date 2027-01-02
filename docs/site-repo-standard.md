# Static site repository standard

This page holds the directory reference from Section 2 of the OKHP3 governance
rules: the shared folder tree, what each folder is for, and what this repo's
folders hold now. [`AGENTS.md`](../AGENTS.md), which every agent session loads,
keeps the short placement rules. Read this page before you add a folder or a new
kind of file, or adapt a script for a sibling site.

Any other section number on this page refers to `AGENTS.md`. Glee-fully Tools
carries its own copy of Section 2, and AskJamie has its own guide. Each site's
own `AGENTS.md` wins where the two differ.

## 2. Shared folder tree

Every OverKill Hill P3 static site repo shares this top-level structure.
Existing siblings converge toward it; deviations are permitted only when
site-specific content genuinely requires a different layout.

```
<repo-root>/
|-- .agents/               Replit Agent working memory (committed; canonical)
|   +-- skills/            agent skills consumed by this app
|-- .github/               GitHub Actions, issue templates
|-- .gitignore
|-- .replit
|-- .replitignore
|-- AGENTS.md              governance for AI agents working in this repo
|-- CHANGELOG.md
|-- CNAME                  GitHub Pages custom domain
|-- CODE_OF_CONDUCT.md
|-- CONTRIBUTING.md
|-- LICENSE
|-- README.md
|-- ROADMAP.md
|-- SECURITY.md
|-- about/                 /about/ page directory
|-- assets/
|   |-- audit/             machine-generated QA and test-run output (JSON, etc.)
|   |-- css/               stylesheets (theme.css is the canonical shared sheet)
|   |-- data/              JSON data files (search-index.json, etc.)
|   |-- docs/              human-authored documentation and audit artifacts
|   |-- downloads/         files offered for direct visitor download
|   |-- img/               brand assets and images (kebab-case filenames)
|   |   |-- favicons/      full favicon set
|   |   |-- library/       extended brand image library (variants, source assets)
|   |   +-- webp/          WebP conversions of PNG/JPG assets
|   |-- js/                JavaScript (app.js, mermaid-init.js, etc.)
|   +-- templates/         reusable HTML page-shell fragments (template-- prefix)
|-- docs/                  top-level GitHub-rendered project documentation
|   +-- archive/           archived and superseded documentation
|-- contact/               /contact/ page directory
|-- favicon.ico
|-- humans.txt
|-- index.html             site homepage
|-- legal/                 /legal/ page directory
|-- llms.txt               LLM crawler guidance
|-- replit.md              Replit-specific project notes (not for GitHub display)
|-- robots.txt
|-- scripts/               Python build, audit, and maintenance scripts
|-- search/                /search/ page directory
|-- site.webmanifest
|-- sitemap.xml
|-- under-construction.html
+-- universe/              /universe/ page directory
```
Each site also has its own unique content directories (e.g. `writings/`,
`projects/`, `found-ry/`, `manifesto/`, `prompt-forge/`, `vault/` for
OverKill Hill) that are not part of the shared standard. Do not remove content
directories that are unique to a site.

## 2.2 Directory purposes and expected contents

The definitions below describe the purpose and expected contents of every
required shared folder. Use this as the placement guide when creating a new
file -- put it in the most specific folder that matches its type. Do not store
working artifacts here (see Section 3). Folders that are currently empty hold
a `.gitkeep` placeholder; remove it when the first real file is added.

---

**`assets/`**
Top-level container for all compiled, generated, and static front-end assets.
No files live directly in `assets/` itself. HTML pages live at the repo root
or in named content subdirectories. Tooling scripts belong in `scripts/`.

---

**`assets/audit/`**
Machine-generated QA and test-run JSON output worth keeping as a dated record.
Written automatically by the validator and QA scripts -- never hand-edited.

Expected file types and naming patterns:
- `links-report-YYYY-MM-DD.json` -- `scripts/check-links.py` output
- `release-manifest.json` -- written by `scripts/build-release.py` inside the
  release package it builds, not in the checkout
- `live-edge-report.json` -- `scripts/verify-live-edge.py` output
- `lighthouse-YYYY-MM-DD.json` -- Lighthouse CI output (if run)
- `screenshots/` subdirectory -- retained visual-QA captures and Playwright failure captures (gitignored at root)
  - `screenshots/canvas/` -- retained captures from the former root `.canvas/` workspace

Human-authored audit reports belong in `assets/docs/`, not here.

---

**`assets/css/`**
Stylesheets only. One canonical file: `theme.css`. It is the shared stylesheet
that drives all three brand tiers (GLOBAL, OVERKILL, GLEE, ASKJAMIE) via
scoped selectors. The CSS Scope Map in `replit.md` documents which line ranges
belong to which scope.

- `theme.css` -- the only file that should normally live here. It is also the only
  place where the design tokens shared with the companion apps are edited. They sit
  between the lines `@forge-tokens:start` and `@forge-tokens:end` in the GLOBAL
  section. `tests/test-forge-tokens.py` checks the block.
- In each companion app, `forge-tokens.css` is a derived copy of that block. The
  app's own `.github/workflows/sync-forge-tokens.yml` opens a pull request when the
  block changes. Never edit the copy by hand. Mermaid Theme Builder keeps it at
  `src/styles/forge-tokens.css`, BPMN for Mermaid at `app/src/styles/forge-tokens.css`.
- `theme.css.bak-*` -- pre-reorg safety backups; delete after verifying the
  reorg succeeded (or gitignore them)

No JavaScript, no data files, no images. All filenames must be kebab-case.
Do not add component-level or page-specific CSS files -- extend `theme.css`.

---

**`assets/data/`**
Structured JSON (or YAML) data files consumed at runtime by front-end scripts
or at build time by maintenance scripts. All files here are auto-generated or
machine-maintained -- do not hand-edit files generated by a script.

Expected files:
- `search-index.json` -- rebuilt by `scripts/build-search-index.py`; powers
  the client-side search engine. Regenerate after any content change.
- `sparkle.json` -- single-source data for the "Today's Sparkle" banner
  (Glee-fully only).
- `icon-map.json` -- mapping of page/tool slugs to image paths; rebuilt by
  `scripts/audit-assets.py` (Glee-fully only).

Audit output and documentation do not belong here.

---

**`assets/downloads/`**
Files offered for direct download by site visitors -- PDFs, ZIPs, exportable
templates, printable guides, prompt protocols. Keep this minimal and intentional.

Expected file types: `.pdf`, `.zip`, `.md` (printable reference docs), `.txt` (fill-in templates), `.csv`.
Naming convention: kebab-case with a version slug or date where relevant, e.g.
`okh-prompt-protocol-v1.md`, `brand-guide-2026.pdf`.

Use `.gitkeep` when empty. Remove it when the first real file is added.
Internal tooling assets, scripts, and site images do not belong here.

---

**`assets/docs/`**
Human-authored project documentation: audit reports, design records, planning
artifacts, cross-site sync guides, and theme/style reference documents. All
files here are Markdown (`.md`). Not crawled -- excluded from the search
indexer, validators, and `sitemap.xml` by every HTML-walking script.

Expected naming patterns:
- `audit-topic-YYYY-MM-DD.md` or `AUDIT-TOPIC-YYYY-MM-DD.md` (historical)
- `LIVE_SITE_EVALUATION_YYYY-MM-DD.md` -- full evaluation reports
- `OPEN_TODOS_YYYY-MM-DD.md` -- deferred work and known placeholders
- `og-image-requirements.md`, `image-usage-report.md` -- standing reference docs
- `sister-site-sync.md` -- cross-site sync constant map and checklist
- Theme guides: `gleefully-replit-theme-guide.md`, etc.

May contain sub-folders for organizing related documents (e.g., `sister-site-sync/`
for cross-site coordination files). Machine-generated JSON output belongs in
`assets/audit/`, not here. Superseded docs move to `docs/archive/`.

---

**`assets/img/`**
All site images served directly to browsers via HTML or CSS. Filenames must be
kebab-case with descriptive slugs and dimension/variant suffixes, e.g.
`brand-hero-wide-1536.png`, `sentinel-waiting-square-1024.png`.

Expected file types: PNG (source), WebP (if not yet moved to `assets/img/webp/`).
For hero images, encode orientation and width in the name:
`<brand>-<subject>-<orientation>-<width>.<ext>`

Sub-folders permitted directly under `assets/img/`:
- `favicons/` -- the complete favicon set (see below)
- `library/` -- reusable brand library and source variants (see below)
- `webp/` -- WebP pipeline output (see below)
- `og/` -- Open Graph card images (AskJamie convention; add to siblings as needed)
- `brandguard/` -- AI/design reference brand assets (AskJamie convention)
- `tool-ettes/` -- per-tool-ette hero images (Glee-fully only)
- `toolbox/` -- toolbox hub images (Glee-fully only)

Do not place favicon files, WebP output, or library variants directly in
`assets/img/` -- use the appropriate sub-folder.

---

**`assets/img/favicons/`**
The complete favicon set for the site. Generated once; rarely changed.
Referenced via `<link rel="icon">` tags in every page `<head>`.

Required minimum set:
- `favicon-16x16.png`, `favicon-32x32.png`, `favicon-48x48.png`
- `android-chrome-192x192.png`, `android-chrome-512x512.png`
- `apple-touch-icon.png`
- `favicon.png` (full-resolution source master)
- `favicon.svg` (vector master, if available)
- `favicon.ico` (legacy; may live at repo root instead)

Do not store nav-bar logos or hero images here.

---

**`assets/img/library/`**
Reusable brand image library: unused variants, alternate crops, source assets,
and color-variant images kept for reference or future use. Files here are not
necessarily referenced by any live page -- this is the on-disk brand archive
so assets are not permanently lost.

Expected file types: PNG source files and WebP counterparts, named in kebab-case
by subject and variant. Do not store WebP pipeline output here -- that belongs
in `assets/img/webp/`. Use `.gitkeep` when the library is empty.

---

**`assets/img/webp/`**
WebP-format output of an image conversion script. Never hand-placed. The
general conversion scripts are archived. Read `scripts/README.md` before
reusing one.

Expected file types: `.webp` only. Filenames mirror the source PNG with a
width or size suffix, e.g. `brand-hero-wide-768.webp`,
`gpt-icon-01-careers-retro-stripe-512.webp`. PNG source files stay in
`assets/img/`. Use `.gitkeep` when the pipeline has not yet been run.

---

**`assets/js/`**
JavaScript files served directly to browsers. No build step; files are served
as-is. No TypeScript, no bundled output. Node.js tooling belongs in `scripts/`.

Expected files:
- `app.js` -- the primary shared script: site search, nav toggle, GA4 analytics
  bootstrap, theme toggle, reading progress bar, scroll reveal, sticky TOC.
- `mermaid-init.js` -- Mermaid ESM initializer; loaded only on pages that
  contain diagrams.

Do not add vendor libraries here. A pinned, self-hosted library goes in
`assets/vendor/<name>/`, as Mermaid does. See Section 2.2.1 for this site's pin.

---

**`assets/templates/`**
Structural HTML shell templates for scaffolding new pages. Development
artifacts only -- excluded from the search indexer, validators, and
`sitemap.xml` by every HTML-walking script.

Expected contents:
- `template--<page-type>.html` files, one per page type, using double-dash
  separator. Each carries a comment block listing every `[[TOKEN]]` before
  `<!DOCTYPE html>`.
- `INDEX.md` or `index.md` / `template-index.md` -- documents every template,
  its token list, and the workflow for creating new pages from it.
- `template-system-prompt.md` -- optional AI prompt document for using
  templates (AskJamie convention; adopt on siblings as needed).

Page types currently templated across the family:
homepage, hub, interior-single, tool/lens detail, error, holding/utility,
article, case study, mermaid-diagram, interior-form, project detail.

Finished published pages do not belong here. Images do not belong here.

---

**`docs/`**
Top-level cross-functional documentation directory rendered by GitHub as the
repo's documentation root. Intended for project-level documents that apply
across planning sessions or across multiple repos -- distinct from
`assets/docs/`, which holds per-site audit and evaluation reports.

Expected contents:
- Cross-site coordination docs: sync plans, dispatch notes, search design specs
- Sprint planning summaries and design decision records
- Integration research and tool evaluation documents
- `.gitkeep` placeholder when empty

Keep `docs/` for planning-level content. If a document is purely a site audit
report, it belongs in `assets/docs/` instead.

---

**`docs/archive/`**
Superseded documentation removed from active use but preserved for historical
context. Triage before adding -- if a document has no future reference value,
delete it rather than archiving it.

Expected contents:
- Completed sprint plans and summaries, prefixed `YYYY-MM-DD-`
- Superseded audit reports replaced by newer versions
- Design decision records for concluded decisions
- `.gitkeep` placeholder when empty

---

**`scripts/`**
Python (`.py`) and shell (`.sh`) maintenance, build, audit, and migration
scripts. Node.js QA runners (`.mjs`) also live here. All filenames must be
kebab-case. Scripts are run manually from the command line or invoked from
`post-merge.sh`; they are never served to browsers.

`scripts/README.md` classifies most scripts as active, reference-only, or
retired. Archived scripts live in `scripts/archive/` and are not pipeline
commands. If a top-level script is not listed there, read its header and check
which workflow or script calls it. The main ones in use:

- **Validators** (exit non-zero on regressions; safe for CI):
  `validate-site.py`, `check-links.py`, `audit-site.py`
- **Generators** (rewrite committed files; each has a `--check` mode):
  `build-site.py`, `build-search-index.py`, `generate-csp.py`, `cache-bust.py`
- **Browser QA:** `responsive-qa.mjs`, `accessibility-qa.mjs`, `csp-qa.mjs`
- **Cross-site sync:** `sync-foundation-files.py`, read-only by default
- **Hook:** `post-merge.sh`

When adapting a script for a sibling repo, update these per-site constants:
`SITE` / `SITE_ORIGIN`, `GA4_ID`, `EXPECTED_THEME_COLOR`, any hardcoded
localStorage key, and any brand-specific image filename lists.
To compare the shared foundation files, use `scripts/sync-foundation-files.py`. Each site copies them with its own `scripts/sync-theme-css.py`.
`docs/cross-site-sync-plan.md` is the May 2026 plan, kept as history.

Scripts that mutate HTML must carry an `<!-- AUTOGEN:<MARKER> -->` comment for
idempotency so re-runs are no-ops on already-processed pages.

Do not place application source code, HTML templates (those go in
`assets/templates/`), or test fixtures here.

## 2.2.1 Per-site directory inventory (OverKill Hill P3)

**Mermaid runtime (pin checked 2026-12-31):** This repository uses
Mermaid **13.0.0**, with the authoritative pin in
`assets/vendor/mermaid/VERSION` and the self-hosted bundle under
`assets/vendor/mermaid/`. The shared
`assets/js/mermaid-init.js` initializes page diagrams;
`assets/js/universe-map.js` initializes the universe diagrams. Follow the
README's Mermaid runtime trust decision when updating the pin and bundle.

Current state of shared directories as surveyed 2026-12-31. Update a row when
what the directory holds changes. Image counts are left out because they go
stale within days; list the directory instead.

| Directory | Current state | Notes |
|---|---|---|
| `assets/audit/` | Not present in a fresh checkout | Gitignored output location for QA scripts; CI uploads its reports as workflow artifacts |
| `assets/css/` | `theme.css` (about 270 KB) | Single canonical stylesheet |
| `assets/fonts/` | Twenty-eight self-hosted WOFF2 subsets, six upstream OFL license texts, provenance metadata | Canonical OKH: Alfa Slab One, DM Sans and JetBrains Mono. Seventeen additional subsets serve BrandGuard-only Baloo 2, Open Sans and Kalam aliases. Release includes font and license files; see `assets/fonts/font-provenance.md`. |
| `assets/data/` | Generated search and runtime data | Rebuild with the owning script and verify with its `--check` mode |
| `assets/downloads/` | `okh-prompt-protocol-template.md`, `overkill-hill-manifesto.md`, `overkill-hill-manifesto-one-page.pdf`, `save-your-ai-setup.txt`, `three-questions-for-any-diagram.pdf` | User-facing downloads: prompt protocol, manifesto as Markdown, one-page manifesto, AI setup template and one-page diagram check |
| `assets/docs/` | About 100 audit, acceptance, and closeout records | Mostly dated evidence; check the date before treating a record as current |
| `assets/img/` | Images used across the site, plus subdirectories | Includes Sentinel, BirdPatrol, MurderBird, and blueprint assets |
| `assets/img/favicons/` | 17 PNG, one ICO, provenance metadata, and subdirectories | Default set plus the MurderBird v2 icon set |
| `assets/img/library/` | PNG and WebP project and article images, and a README | Not every PNG has a WebP pair |
| `assets/img/webp/` | Converted WebP files | The conversion scripts are archived; see `scripts/README.md` before reusing one |
| `assets/js/` | `app.js`, `mermaid-init.js`, `universe-map.js`, `brandguard-fonts.js` | |
| `assets/templates/` | 10 HTML templates plus `index.md` | Article, hub, project-detail, form, and utility types |
| `dist/` | Not present in this checkout | Ignored. The archived `cross-site-sync.py` staged files here; no current script does |
| `docs/` | Publishing, policy, boundary, audit, and cross-site planning docs plus subdirectories | Start with `site-maintenance-map.md` and `publishing.md` |
| `docs/archive/` | 10 archived sprint, audit, and proposal docs | Historical records from 2026 |
| `scripts/` | Active tools plus archived historical tools | See `scripts/README.md` for the current classification |

**OKH-specific sub-folders under `assets/img/`:**
- `assets/img/library/` -- project and article images
- `assets/img/AskJamie/` -- cross-site asset folder (AskJamie brand images stored here
  for cross-site reference); evaluate moving to `assets/img/library/` for clarity

**OKH-specific scripts not present on siblings:** See `scripts/README.md` for
the active list and the separate reference-only/retired archive. Do not copy
an archived command into current instructions without verifying its target
paths and classification.

**Using `scripts/`:** `scripts/README.md` classifies every script as active,
reference-only, or retired -- only active scripts remain at the top level of
`scripts/`; everything else lives in `scripts/archive/` with the
classification and rationale recorded there. Use `scripts/audit-site.py`
for the canonical site audit, `scripts/validate-site.py` for structural
validation, and `scripts/check-links.py`/`scripts/responsive-qa.mjs` for
link and responsive QA. Do not run an archived script without reading its
header and confirming its target paths still apply -- several were written
for an earlier repo layout or reference sibling-site constants. This
convention was ported from `askjamie/scripts/README.md`; see
`docs/sxs-infrastructure-audit-2026-08-29.md` for the full classification
evidence.

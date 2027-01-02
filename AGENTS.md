# Agent Guidelines: OverKill Hill P³

This file is the operating constitution for any AI agent working in this repo.
Read it before touching any file. It applies equally to Replit Agent, Copilot,
Claude, and any other AI assistant.

Cross-reference `replit.md` for site-specific architecture, script inventory,
and current audit state.

## Current Project Context

This section records the repository facts verified during the 2026-09-05
context-alignment pass. Update it when the project shape, entry points, or
validation workflow changes.

### Identity and scope

- Owner-directed MurderBird boundary (2026-09-26): `OKHP3/murderbird-uncaged`
  owns MurderBird creative production and the interactive application. Route
  new music, video, lyrics, model work, source images, and production sessions
  there. This website retains its published story, generated page shells,
  stable delivery assets, and the image/build fixtures still required by site
  checks. Retained source copies are compatibility snapshots, not a second
  production workbench. See `docs/murderbird-repository-boundary.md`.

- Confirmed: this is one Git repository for the OverKill Hill P³™ public static
  site and its public writings, project pages, and supporting artifacts.
- Confirmed: the production-facing site is generated static HTML, one shared
  CSS file, and browser JavaScript. English authoring sources live under
  `site-src/`; `scripts/build-site.py` renders the English published root and
  content pages. Locale HTML is updated using exact-pair translation Agent
  Skills; page-sync detects freshness and `scripts/check-locale-links.py`
  validates structure. The root
  `package.json` provides browser QA scripts and a Playwright dependency; there
  is no root application build system.
- Confirmed: no `_replit/mermaid-theme-builder-preview/` directory exists in
  this checkout. The live Mermaid Theme Builder project page is the static
  HTML under `projects/mermaid-theme-builder/`; do not treat this repository
  as a monorepo.

### Purpose and users

- Confirmed from `README.md` and the homepage: the site is a public portfolio
  and artifact archive for protocol-driven promptcraft, AI systems design, and
  structured visual communication.
- Inferred: primary audiences are prospective collaborators or clients,
  readers of the site's writings, and visitors exploring related projects.
- Unknown: no separate owner brief or formal product requirements document is
  present in this checkout. Do not invent business goals, guarantees, or a
  roadmap beyond the published pages and project documents.

### Architecture and entry points

- `index.html` is the homepage and root of the published static tree.
- `skillz-forge/index.html` is the existing Skillz Forge project page, moved
  from `/projects/skillz/`, which remains a noindex redirect. Its companion
  page is `skillz-forge/skillz-shield/index.html`. Both are peer entries in the
  Our Projects menu, even though Shield has a nested URL.
- `server.py` provides the local no-cache preview server on port 5000.
- `assets/css/theme.css` is the canonical shared stylesheet for the OKH,
  GLEE, and ASKJAMIE brand scopes.
- `assets/js/app.js` provides shared browser interactions, including
  navigation, theme switching, scroll behavior, and site search.
  `mermaid-init.js` is used on pages that render Mermaid diagrams.
  BrandGuard-only font registration uses `assets/js/brandguard-fonts.js` and
  the local font/license companions recorded in `assets/fonts/brandguard-provenance.json`.
  Ordinary pages do not import the catalog; late initialization retains fallback.
- `scripts/sync-universe-map.py` generates universe navigation from the search
  index using `.agents/skills/okhp3-universe-map/`. Default index writes refresh
  the universe source and published HTML; CI verifies rendering and freshness.
- `assets/data/search-index.json` is generated from indexable HTML by
  `scripts/build-search-index.py`; use its `--check` mode for freshness rather
  than relying on a hardcoded entry count.
- `scripts/` contains the active Python, shell, and Node QA tools listed in
  `scripts/README.md`; archived tools are not current pipeline commands.
- Deployment metadata points at a static directory. The public domain and
  hosting arrangement are documented in `README.md`, `CNAME`, and
  `.replit`.

### Validation status

- Confirmed: `scripts/validate-site.py` is the structural site gate; its
  production inventory is derived from the current HTML and sitemap boundaries,
  not a fixed count. It also runs the MTB version and banner checks.
- Confirmed: generated HTML is checked with `scripts/build-site.py --check`,
  and generated search data with `scripts/build-search-index.py --check`.
- Confirmed: the active workflow is `.github/workflows/validate.yml`; it also
  runs the project-status, SEO fixture, CSP, locale-link, cache-bust, audit,
  internal-link, browser, accessibility, embedded-app, and contrast gates.
  `.github/workflows/pages.yml` deploys only the validated SHA-bound release
  artifact.
- Confirmed: `scripts/check-links.py` distinguishes indexable sitemap pages
  from intentional noindex exclusions across localized draft pages, draft
  project routes, and utility or redirect boundaries. Use its current report
  rather than a hardcoded exclusion count.
- Confirmed: `scripts/post-merge.sh` is an active rebuild and validation hook;
  its line-ending contract is recorded in `.gitattributes`.

### Changelog entries

- Don't edit `CHANGELOG.md` in a pull request. Add a small file to
  `docs/changes/` instead; `docs/changes/README.md` shows the format. This keeps
  open pull requests from clashing. `scripts/fold-changelog.py --write` moves
  the notes into `CHANGELOG.md` in a pull request of its own.

### Guidance scope note

The static-site rules in Sections 0 through 8 apply here. Sections 2B and 9
describe sibling TypeScript/Vite repositories. They are in
`docs/web-app-repo-standard.md`. Do not use their `src/`, pnpm, Vite deployment,
or app-governance requirements here.

- Work in small steps. Ask before large refactors.
- Prefer adding tests before changing logic if risk is medium/high.
- Keep changes localized. Avoid touching unrelated files.
- If you need config/secrets, stop and ask. Never invent credentials.
- Summarize what you changed and why at the end.

> **AGENTS.md sync circuit** -- This file is the Tier 0 constitutional authority
> for the OKHP3 repository ecosystem. When another OKHP3 guide is silent or
> ambiguous on a governance matter, this file resolves it.
>
> **What is universal:** Sections 0 (language), 1 (naming), 2.1 (forbidden root
> folders), 3 (detritus), 4 (`.gitignore`), and 7 (guardrails). They apply in every
> OKHP3 repo whether or not that repo's guide repeats them. Sections 5 and 8 are
> prompts to paste when needed.
>
> **What depends on the repo:** The rest of Section 2 covers static sites. Its
> folder reference (Sections 2.2 and 2.2.1) is in
> [`docs/site-repo-standard.md`](https://github.com/OKHP3/OverKill-Hill/blob/main/docs/site-repo-standard.md).
> Sections 2B and 9 cover web applications and are in
> [`docs/web-app-repo-standard.md`](https://github.com/OKHP3/OverKill-Hill/blob/main/docs/web-app-repo-standard.md).
> Read that file only when you work on a web application repo or its rules.
> Section 6 is this brand's contract; each brand has its own. Section 2.2.1 and
> app-level governance (Section 9) are always local.
>
> **How each repo carries the universal rules** (checked 2027-01-01). The guides
> do not have to match line for line, and six of them do not copy the sections.
>
> | Tier | Repo | Its `AGENTS.md` |
> |---|---|---|
> | 0 | [OverKill Hill P³](https://github.com/OKHP3/OverKill-Hill/blob/main/AGENTS.md) | This file |
> | 1 | [OverKill Hill FoundRy](https://github.com/OKHP3/OverKill-Hill-FoundRy/blob/main/AGENTS.md) | Its own guide. Names this repo as the source of universal governance |
> | 1 | [AskJamie FoundRy](https://github.com/OKHP3/AskJamie-FoundRy/blob/main/AGENTS.md) | Its own guide. Takes its governance from OverKill Hill |
> | 1 | [Glee-fully Tools FoundRy](https://github.com/OKHP3/Glee-fullyTools-FoundRy/blob/main/AGENTS.md) | Its own guide. Takes common principles from OverKill Hill |
> | 2, site | [AskJamie](https://github.com/OKHP3/AskJamie/blob/main/AGENTS.md) | Its own guide, with its own section numbers |
> | 2, site | [Glee-fully Tools](https://github.com/OKHP3/Glee-fullyTools/blob/main/AGENTS.md) | Sections 0-8 written out |
> | 2, app | [BPMN for Mermaid](https://github.com/OKHP3/mermaid-diagram-bpmn/blob/main/AGENTS.md) | Its own guide, without numbered sections |
> | 2, app | [Mermaid Theme Builder](https://github.com/OKHP3/mermaid-theme-builder/blob/main/AGENTS.md) | Sections 0-9 written out |
> | 2, app | [Abrahamic Reference Engine](https://github.com/OKHP3/abrahamic-reference-engine/blob/main/AGENTS.md) | Its own guide, with its own section numbers. Defers to this file |
>
> **Tier 1, FoundRy relays,** turn these rules into scaffolds for child repos and
> may define their own registries, templates, and schemas. **Tier 2+, child
> capability repos,** inherit from their parent FoundRy. Their root
> `manifest.yaml` must identify `parent_foundry`, `brand_domain`,
> `governance.naming_pattern`, lifecycle status, and visibility controls.
>
> **Propagation rule:** Change a universal rule here first. Then check the
> FoundRy relays, followed by the sites and apps. Edit a repo only where its guide
> writes the rule out or contradicts it. Put each repo's edit in its own pull
> request, and list in this file's pull request any repo still waiting.
>
> **Override rule:** A repo may override a universal rule in its own guide, which
> then wins in that repo. Say that it is an override, and give the reason.

---

## Repository Hygiene Standard
**Brand:** OverKill Hill P³ (Forge / Rust-orange)
**Body scope class:** none -- this is the default brand; pages set no body class
**Canonical stylesheet:** https://raw.githubusercontent.com/OKHP3/OverKill-Hill/main/assets/css/theme.css
**Version:** 3.5
**GitHub:** https://github.com/OKHP3/OverKill-Hill
**Capability lineage:** `docs/capability-lineage.md` (kept here so this repository does not depend on Notion)
**Local path (Windows):** `C:\Users\jamie\OKH-Local\04_GitHub_Mirrors\overkill-hill`
**Local path (Mac):** `/Volumes/OKH-Local/04_GitHub_Mirrors/overkill-hill` or `~/OKH-Local/04_GitHub_Mirrors/overkill-hill`

This section governs how files and folders are named, what structure all sibling
repos share, what counts as detritus, and the brand contract this repo serves.
It exists because AI agents, left alone, will name files inconsistently across
sessions, scatter working artifacts into the repo root, and leave paste-buffer
transcripts in `attached_assets/`. A reader two months later cannot tell what is
real, what is stale, and what was junk from the start. The rules below stop that.

---

### 0. Language Standard: en-US

This project is authored, owned, and maintained by a United States-based creator.
All user-facing content must use United States English (`en-US`).

**Scope:** UI copy, documentation, README content, release notes, comments intended
for human readers, prompts, tooltips, button text, error messages, validation
messages, QA/QC reports, marketing language, and any new code identifiers
authored in this repo.

**Examples of required US-EN spellings:** color, behavior, organization, optimize,
customize, center, analyze, modeling, artifact, visualization, standardization,
initialize, finalize, prioritize, summarize, license (noun), program, catalog,
fulfill, gray, toward, among, while.

**Protected exceptions (do NOT change spelling in):**
- Direct quotations from external sources
- Proper nouns, brand names, product names
- Dependency, package, or library names
- URLs, file names, route names
- API fields, schema keys, existing code identifiers
- Generated lockfiles or external standards

**Identifier rule:** en-US applies to identifiers authored in *new* code.
Renaming *existing* identifiers (variables, functions, types, exported symbols)
is a breaking change and falls under the same renaming policy as files in
Section 1: update every importer in the same commit, run the build and tests
after, and set up a redirect if anything external depends on the old name. Do
not run a blanket find-and-replace across existing identifiers without explicit
instruction.

**Status:** US English compliance is a required QA/QC gate, not a stylistic
preference. Any output failing this standard is a defect.

---

### 1. Naming conventions

#### 1.1 Default: lowercase with hyphens (kebab-case)

Every file and folder name defaults to lowercase letters and digits, with words
separated by single hyphens. Use this for documentation, configuration, assets,
data files, CSS, plain scripts, and folder names.

Examples that are correct:
- `site-tokens.css`
- `design-system.md`
- `brand-conformance-checklist.md`
- `sync-skills.sh`
- `assets/img/brand-sigil.svg`
- `assets/docs/release-plan.md`
- `scripts/build-search-index.py`

Examples that are wrong and must be renamed when discovered:
- `SiteTokens.css` (PascalCase used for a stylesheet)
- `designSystem.md` (camelCase)
- `BrandConformanceChecklist.md` (PascalCase used for a doc)
- `My Document.md` (spaces)

The convention does not change with file extension. A markdown doc and a YAML
workflow and an SVG asset all follow the same rule.

#### 1.2 The full convention by file role

The rule is "kebab-case by default" with three structural exceptions, all
dictated by ecosystem convention rather than preference. The table below is the
complete decision; deviations from it require an explicit reason.

| File role | Convention | Examples |
|---|---|---|
| Documentation (`.md`) | kebab-case | `design-system.md`, `release-plan.md` |
| Stylesheets (`.css`) | kebab-case | `theme.css`, `site-tokens.css` |
| YAML, JSON, TOML data and config | kebab-case | `sync-tokens.yml`, `palette-defaults.json` |
| Plain scripts (`.sh`, `.py`) | kebab-case | `sync-skills.sh`, `build-tokens.py` |
| Assets (SVG, PNG, WebP, etc.) | kebab-case | `brand-sigil.svg`, `og-cover.webp` |
| Folder names | kebab-case | `assets/img/`, `assets/docs/`, `scripts/` |
| Plain TypeScript modules (`.ts` not exporting a hook or component) | kebab-case | `theme-mode.ts`, `chat-store.ts` |
| React hooks (`.ts` exporting `useFoo`) | camelCase matching the hook | `useTheme.ts`, `useDebounce.ts` |
| React components (`.tsx`/`.jsx`) | PascalCase matching the component | `ChatPane.tsx`, `MessageList.tsx` |
| Root governance files | ALL CAPS (ecosystem convention) | `README.md`, `LICENSE`, `CHANGELOG.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`, `SECURITY.md`, `AGENTS.md`, `SKILL.md` |
| Tool-required filenames | Whatever the tool requires | `package.json`, `tsconfig.json`, `vite.config.ts`, `.gitignore`, `.replit`, `.npmrc`, `.prettierrc`, `Makefile`, `CNAME` |
| Web-standard files | Whatever the spec dictates | `humans.txt`, `robots.txt`, `llms.txt`, `404.html`, `_headers`, `favicon.ico`, `site.webmanifest` |

#### 1.3 The "why" behind the three structural exceptions

The three non-kebab cases (PascalCase components, camelCase hooks, ALL CAPS
governance) are not aesthetic choices. They are ecosystem signals.

- PascalCase `.tsx` matches the React component it exports, so the filename and
  the JSX tag read the same: `import Button from './Button'; <Button />`.
  Renaming it to kebab-case breaks tooling assumptions.
- camelCase `useTheme.ts` matches the hook function name. The convention is
  universal in the React ecosystem.
- ALL CAPS root files (LICENSE, README, etc.) trigger special rendering on
  GitHub and are recognized by virtually every tool that scans repos.
  Renaming them costs visibility.

Everything else is kebab-case because it is the most readable choice in URLs,
shell history, and `ls` output, and the broadly accepted default across modern
web ecosystems.

#### 1.4 Code identifiers are separate from filenames

These rules govern filenames and folder names only. Identifiers inside code
follow their language conventions: TypeScript uses `camelCase` for variables
and `PascalCase` for types; CSS custom properties use `--kebab-case`; Python
uses `snake_case`. Do not change identifiers when renaming files.

#### 1.5 Decision tree (when in doubt)

1. Is it a root governance file with a universally expected name (`README`,
   `LICENSE`, `CHANGELOG`, etc.)? Keep the ALL CAPS conventional name.
2. Is it a tool-required filename (`package.json`, `tsconfig.json`, dotfile,
   etc.)? Use whatever the tool requires.
3. Is it a `.tsx`/`.jsx` exporting a React component? Use PascalCase matching
   the component.
4. Is it a `.ts` exporting a React hook (`useFoo`)? Use camelCase matching the
   hook.
5. Otherwise: kebab-case.

#### 1.6 Renaming policy

Renaming a file changes import paths and deployed URLs. When fixing a casing
violation:
- Update every importer in the same change.
- If the file is referenced by a deployed URL, add a redirect or keep a stub
  at the old path until traffic clears.
- Never rename without running the build and tests after.

---

### 2. Where files go

Every OverKill Hill P³ static site repo, including AskJamie and Glee-fully Tools,
shares one top-level structure. The full folder tree, the purpose of each folder, and what
this repo's folders hold now are in
[`docs/site-repo-standard.md`](https://github.com/OKHP3/OverKill-Hill/blob/main/docs/site-repo-standard.md).
Read it before you add a folder or a new kind of file, or adapt a script for a
sibling site. For everyday edits, this table is enough.

| What you are adding | Where it goes | Rule |
|---|---|---|
| Page | `site-src/` for English sources | `scripts/build-site.py` renders the published HTML. Translated pages are updated with the translation skills |
| CSS | `assets/css/theme.css` | The only stylesheet. Extend it; do not add page or component files |
| Shared design token | The `@forge-tokens` block in `theme.css` | The companion apps copy this block. Never edit their `forge-tokens.css` by hand |
| Browser JavaScript | `assets/js/` | Served as is, with no build step. Node tools go in `scripts/` |
| Third-party library | `assets/vendor/<name>/` | Pinned and self-hosted. The Mermaid pin is `assets/vendor/mermaid/VERSION`; follow the README's trust decision to change it |
| Site data | `assets/data/` | Do not hand-edit a generated file, such as a search index. Run its script. `performance-budget.json` is edited by hand |
| Image | `assets/img/` | Favicons, `library/`, and `webp/` have their own subfolders. `webp/` holds script output only |
| Visitor download | `assets/downloads/` | Finished files only |
| Page template | `assets/templates/` | `template--<page-type>.html`, never a published page |
| Audit or evaluation report | `assets/docs/` | Markdown written by a person or agent |
| Machine-written QA output | `assets/audit/` | Gitignored. Never edited by hand |
| Planning or policy document | `docs/` | Superseded documents move to `docs/archive/` |
| Maintenance script | `scripts/` | Check its status in `scripts/README.md`. Do not run an archived script without reading its header |

Scripts that change HTML must carry an `<!-- AUTOGEN:<MARKER> -->` comment so a
second run changes nothing. Do not remove content folders that are unique to a
site, such as `writings/`, `projects/`, `found-ry/`, `manifesto/`,
`prompt-forge/`, and `vault/` here.

#### 2.1 Folders that must not exist at the repo root

These names are reserved for detritus (see Section 3) and must not be used
as legitimate folders: `_unused/`, `attached_assets/`, `attached-assets/`,
`_drafts/`, `_scratch/`, `_old/`, `tmp/`, `temp/`, `unused/`.

---

### 3. Detritus (what does not belong in version control)

Replit Agent generates working artifacts during a build. Some are useful in
the moment and become noise the next week. The categories below are detritus
by default and must be gitignored, moved to a proper home, or deleted.

#### 3.1 Replit working-buffer artifacts

- **`attached_assets/`**: paste-buffer transcripts and screenshots from Replit
  Agent prompts. Filenames look like `Pasted--<title>-<timestamp>.txt` or
  `image_<timestamp>.png`. Never useful after the session. Always gitignore.
  Delete from history if accidentally committed.
- **`_unused/`**: code Replit moved out of the way during a refactor. Read it
  once to confirm nothing important is stranded, then delete the folder.
- **`attached-assets/`** (hyphen variant) and **`unused/`**: same rules.

#### 3.2 Test and build output

- **`test-results/`**: Playwright run output. Always gitignored. Delete if
  committed.
- **`playwright-report/`**: same.
- **`coverage/`**: same.
- **`build/`**, **`.next/`**, **`.vite/`**: build output. Gitignore.
- **`dist/`**: build output on most projects. Gitignore. **Exception: OverKill Hill P³.**
  Here `dist/` was the staging area for the archived cross-site sync tool. It
  stays gitignored. If a local copy exists, look inside before deleting it.
- **`node_modules/`**: already gitignored by default; verify.

#### 3.3 IDE and OS junk

- **`.DS_Store`**, **`Thumbs.db`**, **`.idea/`**, **`.vscode/`** (with
  team-specific settings): gitignore unless the project deliberately ships a
  workspace config.

#### 3.4 Stale planning artifacts

- **`_replit/`**: old Replit working notes that may contain genuinely useful
  audits or sprint plans. Triage before deleting: move anything worth keeping
  into `assets/docs/` or `assets/docs/archive/`, delete the rest.

#### 3.5 Duplicated content from sibling repos

When an agent copies a skill or asset from another repo, it sometimes lands in
the wrong repo. If the skill or folder is not actually owned by this app,
remove it.

#### 3.6 Pre-deploy preview directories

Pre-deploy previews of sibling apps copied into this repo are dead weight once
the live URL is deployed. Delete them.

---

### 4. Required `.gitignore` entries

Every OKHP3 repo must include at least the following. Add these where absent.

```
# Replit working-buffer artifacts
attached_assets/
attached-assets/
_unused/
unused/

# Test and build output
test-results/
playwright-report/
coverage/
dist/
build/
.next/
.vite/

# IDE / OS
.DS_Store
Thumbs.db
.idea/

# Node
node_modules/
*.log
```

If a folder in this list is currently tracked, remove it from the index before
committing the `.gitignore` change so it disappears from tracking.

---

### 5. Decrapify command (reusable instruction)

When the repo accumulates working artifacts, paste this message to Replit Agent:

> **Decrapify this repo per the Repository Hygiene Standard in `AGENTS.md`
> Section 5.** Triage, do not just delete. Produce a plan first, then execute
> on confirmation. Cover: `attached_assets/` and any hyphen variant, `_unused/`,
> `test-results/`, `playwright-report/`, `coverage/`, `dist/`, `build/`,
> `_replit/` (triage into `assets/docs/` or `assets/docs/archive/` before
> deleting), any duplicated sibling-repo content, any file or folder violating
> Section 1, and any forbidden folder name from Section 3. Output a plan with
> four sections: A. DELETE / B. GITIGNORE-AND-UNTRACK / C. TRIAGE-THEN-DELETE /
> D. RENAME. Wait for "go" before executing.

---

---

### 6. Brand contract (OverKill Hill P³)

This repo serves the OverKill Hill P³ brand.
Canonical reference: https://raw.githubusercontent.com/OKHP3/OverKill-Hill/main/assets/css/theme.css

OverKill Hill P³ Forge motif declared values:

| Aspect | Value |
|---|---|
| Body scope class | none -- this is the default brand; pages set no body class |
| Display font | Alfa Slab One |
| Body font | DM Sans |
| Mono font | JetBrains Mono |
| Primary accent | rust-orange `#c46a2c` |
| Secondary accent | amber `#e6a03c` |
| Header surface | teal `#1c3a34` |
| Light page background | `#f0ebe5` (warm paper) |
| Light ink | `#0f172a` (deep navy) |
| Dark mode | espresso/slate-blue family |
| Mermaid line/border | `#c46a2c` |
| Tone | precise, editorial, forge-mode |

**Forbidden in this brand's design system:**
- Coral `#d94f63` (that is Glee-fully)
- Aqua/teal `#2d6f7e` as a primary accent (that is AskJamie)
- Fredoka or Baloo 2 headings (those are Glee-fully and AskJamie)
- Any font outside Alfa Slab One / DM Sans / JetBrains Mono

**Note on BFS content:** The site hosts an independent prototype page at
`/projects/bfs-framing-intelligent-futures/`. BFS brand colors, images, and
copy on that page are intentional content, not violations. The prohibition above
applies to OverKill Hill's own design system, not to that page. It is not
client work, so keep it to public information.

---

### 7. Universal guardrails

These apply in every session, regardless of task:

- No em dashes anywhere (code, comments, copy, commit messages). Use periods
  or restructure the sentence.
- No AI filler in copy or comments: not "seamlessly," "robust," "powerful,"
  "effortlessly," "elevate," "unleash."
- Tailwind v4 only if Tailwind is in use: no `tailwind.config.js` (tokens live
  in CSS via `@theme inline`).
- No new dependencies unless explicitly requested.
- All user-facing content must use US English per the Language Standard in
  Section 0. UK and Commonwealth spellings are defects, not stylistic variants.
- Preserve standalone punchy lines in copy -- do not consolidate them into
  surrounding paragraphs. A one-sentence paragraph is intentional.
- ROY principle: understanding produced divided by explanation invested --
  verbosity must earn its space. If a shorter phrasing conveys the same meaning,
  use it.
- AutoCAD version in use is R10 -- locked, not negotiable. Do not suggest
  upgrades or reference features from later releases.

---

### 8. US English audit command (reusable instruction)

When the repo accumulates UK or Commonwealth spellings, paste this message to
Replit Agent:

> **Run the US English audit per the Language Standard in `AGENTS.md` Section
> 0.** Produce a QA summary first; execute corrections only after I say "go."
> Cover: UI copy, docs, README, release notes, human-readable comments,
> prompts, tooltips, error and validation messages, and QA/QC reports. Apply
> protected exceptions in Section 0. For existing code identifiers with UK
> spellings, list them as renaming candidates but do not auto-rename without
> confirmation. Output: (1) files scanned, (2) files to change, (3) UK spellings
> found with location, (4) US-EN replacements proposed, (5) protected exceptions
> intentionally left unchanged with reason, (6) identifier renaming candidates
> flagged for separate handling, (7) final confirmation the report itself
> contains no UK spellings. Wait for "go." No em dashes.

---

## Imported Claude Cowork project instructions

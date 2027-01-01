# Web application repository standard

This page holds Sections 2B and 9 of the OKHP3 governance rules. They cover the
TypeScript and Vite app repos, not this static site, so they are kept out of
[`AGENTS.md`](../AGENTS.md), which every agent session loads. Any other section
number on this page refers to `AGENTS.md`, unless the text names another repo.

Used by [Mermaid Theme Builder](https://github.com/OKHP3/mermaid-theme-builder)
and [BPMN for Mermaid](https://github.com/OKHP3/mermaid-diagram-bpmn). Each app's
own `AGENTS.md` wins where the two differ.

## 2B. Web application repo structural standard

OKHP3 web application repos (TypeScript / Vite / React / Tailwind v4) use one of
the two layouts in Section 2B.1. The tree below is the flat layout, as Mermaid
Theme Builder (MTB) uses it. Web application repos differ from static site repos in
that source code is compiled, output lands in `dist/`, and GitHub Pages deployment
is driven by a CI workflow rather than committed HTML files.

```
<repo-root>/
|-- .agents/                  Replit Agent working memory (committed; canonical)
|   +-- skills/               agent skills consumed by this app
|-- .github/
|   |-- workflows/            GitHub Actions (CI, Pages deploy, e2e, link-check,
|   |                         release-gate, skill-tests, sync-forge-tokens)
|   |-- dependabot.yml
|   |-- FUNDING.yml
|   +-- copilot-instructions.md
|-- .gitignore
|-- .npmrc
|-- .prettierrc
|-- .prettierignore
|-- .replit
|-- .replitignore
|-- AGENTS.md                 governance for AI agents working in this repo
|-- CHANGELOG.md
|-- LICENSE
|-- README.md
|-- docs/                     human-authored design, product, and process docs
|-- e2e/                      end-to-end tests (Playwright)
|-- examples/                 .mmd or other reference input files (authoring only;
|                             not compiled; content may be inlined into src/data/)
|-- index.html                Vite entry point (at repo root for flat layout)
|-- package.json              the app package (named @workspace/<app-name>)
|-- playwright.config.ts
|-- pnpm-lock.yaml
|-- pnpm-workspace.yaml       workspace wrapper; retains catalog: version pins and
|                             Replit artifact registration even in single-app repos
|-- public/                   static assets copied verbatim into dist/ by Vite
|-- replit.md                 Replit-specific project notes
|-- scripts/                  build, maintenance, and authoring scripts
|-- skills/                   SKILL.md packages this app owns or ships
|   +-- <skill-name>/         one folder per skill package
|-- src/                      application source (the app lives here)
|   |-- __tests__/            unit and component tests (Vitest)
|   |   +-- __snapshots__/    generated snapshot files (gitignored or regenerable)
|   |-- components/           PascalCase React components
|   |-- data/                 static data files (kebab-case filenames)
|   |-- hooks/                React hooks (camelCase: useFoo.ts)
|   |-- lib/                  pure logic modules (kebab-case filenames)
|   |-- pages/                top-level route components (PascalCase)
|   |   +-- tabs/             tab-level route sub-components
|   |-- styles/               CSS files including forge-tokens.css (derived from
|   |                         theme.css; see Section 2, never hand-edit)
|   |-- App.tsx               root shell component
|   |-- index.css             global Tailwind directives and CSS custom properties
|   |-- main.tsx              Vite entry point (React root mount)
|   +-- vite-env.d.ts         Vite environment type declarations
|-- standards/                process standards and reference checklists
|-- tsconfig.base.json        shared strict TypeScript defaults
|-- tsconfig.json             app typecheck config (extends tsconfig.base.json)
|-- vite.config.ts            Vite build config (base path injected via env var)
+-- vitest.config.ts          Vitest unit test config
```

Additional directories that may be present depending on the app:

- `artifacts/<app-name>/.replit-artifact/artifact.toml` -- Replit platform
  registration file. It must not be deleted. MTB keeps it at
  `artifacts/mermaid-theme-builder/.replit-artifact/`, beside a thin package
  shell. BPMN for Mermaid keeps it at `app/.replit-artifact/`.
- `artifacts/<other-name>/` -- a separate package or design mockup, not the app.
- `context/` -- variable layer templates (BPMN for Mermaid only)
- `evals/` -- eval fixtures and rubrics (BPMN for Mermaid only)

### 2B.1 Two accepted layouts

| | Flat | App package |
|---|---|---|
| Used by | Mermaid Theme Builder | BPMN for Mermaid |
| App source | `src/` | `app/src/` |
| App package | Root `package.json`, named `@workspace/<app-name>` | `app/package.json`, named `@workspace/<app-name>`; the root package is a workspace shell |
| Build output | `dist/public/` | `app/dist/public/` |
| When to use | One app and nothing else to publish | The repo also ships another package, such as an npm library |

Start a new app flat. `pnpm-workspace.yaml` alone does not mean a repo holds
several packages. Read its `packages:` list.

Do not place application source code under `artifacts/<app-name>/src/`. If it
is found there, that is a Replit scaffolding artifact requiring correction.

### 2B.2 Build output and deployment

Web application repos always gitignore `dist/`. It is pure Vite build output and
must never be committed.

GitHub Pages deployment runs from one workflow: `deploy-pages.yml` in MTB,
`deploy-gh-pages.yml` in BPMN for Mermaid. The workflow passes the base path
(`/mermaid-theme-builder/` or `/mermaid-diagram-bpmn/`) through the `BASE_PATH`
environment variable, so do not hardcode it. MTB's config throws when `PORT` or
`BASE_PATH` is missing. BPMN's falls back to port 3000 and `/`, so a build
without `BASE_PATH` succeeds but breaks on Pages.

### 2B.3 Folders that must not exist at the repo root

Same reserved names as static site repos: `_unused/`, `attached_assets/`,
`attached-assets/`, `_drafts/`, `_scratch/`, `_old/`, `tmp/`, `temp/`, `unused/`.

Additionally reserved in web app repos: `build/`, `.next/`, `.vite/` (Vite
internal cache -- gitignore but do not commit).

### 2B.4 Web app decrapify command (reusable instruction)

When the repo accumulates working artifacts, paste this message to Replit Agent:

> **Decrapify this repo per the Repository Hygiene Standard in `AGENTS.md`
> Section 5, and Section 2B.4 of
> https://github.com/OKHP3/OverKill-Hill/blob/main/docs/web-app-repo-standard.md.** Triage, do not just delete. Produce a plan
> first, then execute on confirmation. Cover: `attached_assets/` and any hyphen
> variant, `_unused/`, `test-results/`, `playwright-report/`, `coverage/`,
> `dist/`, `build/`, `_replit/` (triage contents into `docs/` or
> `docs/archive/` before deleting), any duplicated sibling-repo content, any
> file or folder violating the naming rules in Section 1, and any folder name
> listed as forbidden in Section 2B.3 of that page. Do NOT delete any
> `.replit-artifact/artifact.toml` -- it is a required Replit platform file.
> Ensure `.gitignore` covers everything in Section 4 and `git rm -r --cached`
> anything that became newly-ignored. Output a plain-text plan with: each item,
> category (gitignore-only, delete, triage-then-delete, rename), justification,
> and risk. Wait for "go" before executing. No em dashes in the plan.

---

## 9. App-level governance

The sync circuit at the top of [`AGENTS.md`](../AGENTS.md) says which sections are universal.
Section 9 is different. It defines the *slot* for app-level governance content -- content that is
intentionally local to one repo and must not be synchronized across siblings.

Web application repos cover these topics in their own guides. MTB numbers them as
Section 9. BPMN for Mermaid covers most of them under its own headings.
Static site repos do not carry a Section 9.

### 9.1 Project identity and brand firewall

What this project is. What it is not. Which brand properties it is allowed to
reference. Which third-party brands are explicitly prohibited. The canonical
disclaimer to include in README and major docs.

### 9.2 Architecture constraints

What this app must never do. Examples: no backend server, no user authentication,
no AI API calls, no payment processing, no file upload, no analytics that capture
pasted content, no forked or copied dependencies.

### 9.3 Core workflow

The user-facing workflow the app implements. This must be preserved at all times.
Any change that breaks the core workflow is a defect, regardless of other intent.

### 9.4 Dependency governance

Rules for managing the app's primary external dependencies. Which dependencies
are managed via npm. Which must never be forked or copied into the repo. What
update and review process applies. Which constants or registry files must be
manually updated after each dependency version change.

### 9.5 App-specific conventions

Rules that apply only to this app's codebase. Examples: which file is the
canonical data source for a given capability, which generated directories must
not be hand-edited, which validation commands must pass before commit, which
naming tokens must be used for UI classes.

### 9.6 Per-app directory inventory

Current state of the repo's directories as surveyed on a given date. Format
matches Section 2.2.1 of [`site-repo-standard.md`](site-repo-standard.md) -- a table of directory, current
state, and notes. Updated here when the inventory changes materially.

### 9.7 Deprecated files and workflows

Files or GitHub Actions workflows that have been superseded and are safe to
delete. Named explicitly here so agents do not treat them as live.

---

**Note for agents reading a web app AGENTS.md:** The above subsections (9.1-9.7)
define the expected structure. Each web app repo fills them with its own content.
Before adding a missing subsection, check whether the guide covers the topic
under another heading. If it does not, add it on the next governance pass, but
do not invent content for it.

# ADR-0002: Eleventy as a Static-Site Build Layer for Replit and GitHub Pages

## Status

Proposed, not adopted. Recorded 2026-12-12 from a ChatGPT thread captured 2026-06-14.

This site does not use Eleventy today. Its English pages are rendered by the
repository's own commit-time generator, `scripts/build-site.py`, from sources
under `site-src/`. Nothing in this record changes the build, the deployment
path or the validation gates. It preserves the proposal and the reasoning so
the option can be reopened deliberately instead of rediscovered.

## Context

The source thread began as a naming question. "Eleven Tee" and "11-ty"
resolve to **Eleventy**, usually stylized **11ty**. Its canonical repository
is `11ty/eleventy` on GitHub, and its documentation lives at
<https://www.11ty.dev/>.

The thread placed Eleventy precisely. It is a static site generator: a
build-time tool that takes Markdown, HTML, templates, layouts, data files,
includes and assets, and emits static HTML, CSS and JavaScript. It is not a
hosted platform, app framework, CMS, visual builder or agent. It does not
decide what to publish, generate strategy or deploy on its own. It transforms
governed source into static output, which keeps the control plane with the
human and the repository.

The thread then fit it into the existing workflow without displacing anything:

| Layer | Role in the proposed lane |
| --- | --- |
| Replit | Workshop: edit source, run commands, use coding assistants, test, push |
| Eleventy | Build step inside the workshop: compile layouts, includes, collections and data into static pages |
| GitHub | Source of truth: source files, config, history, commits, workflows |
| GitHub Pages | Hosting target for the built output |

The case for it, as captured:

- **Less repeated markup.** Define layouts, includes, collections and data
  once, then publish by adding or updating Markdown and data records instead of
  hand-editing every page shell, nav block and project card.
- **Build once, serve cheap.** Work moves to build time; pages are generated
  once and hosted as plain files, so runtime cost and repeated execution stay
  near zero.
- **Image optimization as a build step.** Eleventy does not convert images by
  itself, but its image plugin (or adjacent Node tools) can generate WebP
  variants and responsive markup from source images.
- **Salvageable dependency risk.** Plugins bring maintenance risk: breaking
  changes, churn and abandonment. Because they are plain-text JavaScript and
  Node modules rather than opaque binaries, a stalled plugin can be inspected,
  forked, patched, replaced or rewritten, and AI coding assistants lower the
  cost of doing that.

Two facts in this repository bear on the proposal (inferred from the current
checkout, not from the source thread):

1. The core benefit the thread wanted, one shared layout instead of
   hand-maintained page chrome, is already delivered by `scripts/build-site.py`,
   which renders shared chrome into ordinary committed HTML and verifies it with
   `--check`.
2. An archived October 2026 options review in `docs/archive/` scored "rebuild on
   an SSG (Eleventy or Astro)" as high effort with regression risk across every
   published URL and locale, and noted that the existing generator already does
   the SSG job. That review is a historical proposal, not a ratified decision.

## Decision

**Proposed, as captured:** treat Eleventy as an additive build layer inside the
Replit, GitHub and GitHub Pages lane, and adopt it only incrementally:

1. Pilot it on a small branch for one contained surface, preferably the
   writings or projects section.
2. Define a minimal content model: title, summary, canonical URL, project
   status, repo URL, tags, date and page type.
3. Convert one hand-authored page into Markdown plus layout plus data.
4. Add one shared layout and one project-card include.
5. Add image optimization only after the content and layout pipeline works.
6. Keep GitHub Pages as the deployment target.
7. Do not migrate the full site until the first section proves the pattern.

**Current position (this record):** not adopted. The proposal stays open as a
considered option. Reopen it only if the in-repo generator stops meeting the
need, for example if a content model with collections, per-item data files or
build-time image variants becomes a requirement that `build-site.py` cannot
carry without becoming a second framework.

## Consequences

### If the pilot were adopted

- Repeated page structure would move into Eleventy layouts and includes, and
  content would become Markdown and data records.
- A Node build dependency and a plugin surface would enter the release path,
  and every existing gate (`build-site.py --check`, search-index freshness,
  locale-link checks, CSP and link validation) would need an equivalent or a
  documented replacement before any section switched over.
- Two generators would coexist during the pilot, which is the main operational
  cost the incremental path accepts.

### By not adopting it now

- No new dependency, no change to the deployment topology and no regression
  risk to published URLs or locales.
- The repository keeps a bespoke generator that only this project maintains;
  that tradeoff is explicit rather than accidental.

## Open questions

- Is there a surface where the content model outgrows `build-site.py`, such as
  a writings index with per-article data files? (unresolved)
- If image variants are wanted, should they come from an Eleventy plugin or from
  the repository's existing image scripts? (unresolved)
- Would a pilot live in this repository or in a separate static-site
  infrastructure repository, which the capture listed as a possible future
  home? (unresolved)

## Source

ChatGPT thread "Eleventy as Static-Site Build Layer for Replit + GH Pages,"
dated 2026-06-14, held as a ChatGPT-written capture record. Private capture
record retained in the user's own records; URL withheld. The original thread
link was never recorded, so this record rests on the capture's summary rather
than verbatim turns. Promoted to this repository 2026-12-12.

# Changelog

All notable changes to the **OverKill Hill P³™** public repository should be recorded here.

## 2027-01-02: Article links look like links

- Give links in article paragraphs and captions the amber link color and an underline. They had looked like plain text in
  First Diagram, BPMN for Cookies and 3 Years with ChatGPT. Buttons and other styled links are unchanged.
- Test the underline in `tests/reader-access.test.mjs`. AskJamie and Glee-fully pages don't use the new rule.

## 2027-01-01: An alert when the Theme Builder page falls behind the app

- Compare the version on the Theme Builder project page with the app's main branch once a day. Open one issue when the page
  is behind, and close it when the page catches up. The page had stayed on v0.16.1 after the app moved to v0.17.0. No page
  changed.

## 2027-01-01: Mermaid Theme Builder v0.17.0, and research claims that hold up

- Move the Theme Builder page, its status record and three regional status cards from v0.16.1 to v0.17.0, which the app has
  run since December 31. The installation examples stay on v0.14.0, the newest tag.
- Replace the page's research section. "98 sources" and "9 rounds" of AI testing have no record behind them, and the article
  it cited describes two rounds and says that it wasn't a controlled benchmark. The section now links public requests and says
  what hasn't been measured.
- Drop an uncounted "3-5 follow-up prompts" and the claim that every behavior has a passing test. Call the article an
  article, not a research report.
- Say what v0.14.0 lacks beside the installation examples: the drift check and the fix for harmful font names.
- Match the app's own notes on which hosts apply theme variables and draw the Neo and Hand-Drawn looks. Drop two setup
  times that nobody measured.

## 2027-01-01: One command records a shared file release

- Add `scripts/record-foundation-release.py`. It writes the dated record of the commits CI compares, and updates
  `validate.yml` and `scripts/README.md` to match. CI now fails when they name different commits.
- Describe in `replit.md` how Glee-fully and AskJamie copy the shared files, and that they are edited here only. No page
  changed.

## 2027-01-01: An offer page for mapping one process

- Add `/one-process/`, a fixed-price process mapping offer with a sample for a made-up tent rental company, and link it
  from the BPMN for Mermaid page.

## 2027-01-01: A shorter AGENTS.md

- Move the folder tree, folder descriptions, and folder inventory from Section 2 of `AGENTS.md` to
  `docs/site-repo-standard.md`, and put a short "where files go" table in their place. Agents load about 530 lines each
  session, down from 882. The rules are unchanged.
- Add the Abrahamic Reference Engine to the shared-rules table, and fill in the AskJamie FoundRy row. No page changed.

## 2027-01-01: The manifesto on one page

- Add the theatrical cut of the manifesto, a one-page PDF with the twelve principles in the page's own words, and link it
  from the start of the principles.
- Add a test that fails if a line on the sheet no longer matches the manifesto, and a script that rebuilds the PDF.
- Correct the README: the locked `AutoCAD 10` wording is in the First Diagram article, not the manifesto.

## 2027-01-01: The BPMN page names plugin version 0.4.1

- Name 0.4.1, the version on npm since December 31, in the status box and the project facts of the BPMN for Mermaid page.
  The syntax note says 0.4, because a patch release does not change the syntax.

## 2027-01-01: The manifesto as one Markdown file

- Add the full text of the manifesto as a Markdown download, to attach to an AI assistant. Link it from the manifesto page
  and `llms.txt`.
- Build it from the page with `scripts/build-manifesto-markdown.py`. A test fails if the two fall out of step or the file
  leaves out a paragraph.

## 2027-01-01: Readable dark mode on Glee-fully

- Fix the shared stylesheet for Glee-fully pages in dark mode. A light page background had stayed behind light text, so
  headings and paragraphs outside cards nearly disappeared. The Sparkle banner, quiet buttons, search labels, the Ko-fi
  panel and the Universe heading are readable too. OverKill Hill and AskJamie pages look the same as before.
- Test Glee-fully's dark mode in `tests/reader-access.test.mjs`, from the device setting and from a saved choice.

## 2027-01-01: First Diagram links back to the manifesto

- Link the First Diagram article to manifesto principles 3, 5 and 6, where it covers the same ideas. The manifesto already
  linked to the article.

## 2026-12-31: Shared file checks use current sister-site versions

- Compare `theme.css`, `app.js` and `mermaid-init.js` with the current Glee-fully and AskJamie versions in CI, not the
  ones from September. The commits are listed in `docs/audit/foundation-release-2026-12-31.md`. No page changed.

## 2027-01-01: Smaller published site, shorter security policy, faster checks

- Publish an image from `assets/img/library/` only when a page names it. The published site drops from 203 MB to 72 MB.
  Nothing is deleted from the repository, and no page changes.
- Stop hashing structured data in the security policy, because browsers never run it. Standard pages go from 38 script
  hashes to 7, and editing one article's structured data no longer changes every page.
- Run the slow browser checks side by side. The required check keeps its name and passes only when every group passes.

## 2026-12-31: One copy of the skill promotion package

- Remove the root `skills/` folder. Its nine files were identical to `.agents/skills/okhp3-skill-promotion/`, which stays.
  No page changed.

## 2026-12-31: Square hero images on phones, and no unused Mermaid script

- Let square hero images fill their column on phones, on Telling Forward, Found-Ry, Legal and Contact. A height limit had
  left them narrower than the column, with a dark strip beside the first two.
- Remove the Mermaid diagram script from nine pages that have no diagram, and from two en-GB drafts, so visitors no longer
  download it there. The shared security policy drops the script hashes nothing uses.

## 2026-12-31: First Diagram comparison entries at a readable size

- Show the six left-to-right entries on the V1 and V2 comparison pages at about 12 pixel text inside their own scroll
  panels. They are drawn 4,000 to 6,300 pixels wide, and fitting them to the page had left text of 2.5 to 4 pixels. The
  entries themselves are unchanged.
- Raise the tall entries on a phone to at least 9 pixel text and open each panel on its first box. Name every scroll
  panel for screen readers, and print whole diagrams.
- Restore the authored line breaks in the entries. The shared Mermaid script had dropped them, which ran words together.
- Extend `tests/diagram-legibility.test.mjs` to check text size and line breaks on these pages.

## 2026-12-31: Lighter homepage image, and the Fiverr link paused

- Serve the homepage ETCH-AI-SKETCH image as a 232 KB WebP in place of the 1.86 MB lossless one. The original PNG stays
  as the fallback. The build and comparison scripts follow the new file.
- Pause the Fiverr link across the site: the footer, the project page buttons, the About page, and the structured data.
  Get in touch and the email address stay.
- Remove the second archived copy of the October 1 site-enhancement proposal. The first copy stays in `docs/archive/`.

## 2026-12-31: Only the latest commit publishes

- Skip publishing when `main` has moved to a newer commit. A slower run for an older commit could put an older site back.
- Let every waiting deployment keep its place in the queue.

## 2026-12-31: Project diagrams readable in both themes and on phones

- Redraw the Physical Architecture diagram on the Mac Studio Local AI Workbench page. Its labels were near-white on the
  light page and about 6 pixels tall. The parts and connections are unchanged, though five
  services now share two boxes. Both wide diagrams have a text version.
- Show the full "Retrieval, next phase" label on the Capability Map. The parentheses had hidden the first word.
- Give project-page diagrams a dark surface, so pale connecting lines show in the light theme. On a phone they scroll
  inside their own panel instead of shrinking to text as small as 5 pixels.
- Stop the shared diagram colors from giving a label the same color as its box, which hid labels on three
  First Diagram comparison pages.
- Build automatic diagram descriptions from the diagram text, not its color settings.
- Keep the "On This Page" menu inside its own column. On two project pages it covered the closing panel.
- Add `tests/diagram-legibility.test.mjs` to CI. It checks contrast and descriptions on every published diagram in
  both themes, and text size on a phone for the project diagrams. Some First Diagram comparison drawings stay
  very small.

## 2026-12-31: Web application rules move out of AGENTS.md

- Move Sections 2B and 9 of `AGENTS.md` to `docs/web-app-repo-standard.md`. They describe the two app repositories, not this
  site, and every agent session was loading them. The rules are unchanged.

## 2026-12-31: Readable text, visible focus and plain-English terms

- Fix the Ko-fi section of the Contact page, which was almost invisible in dark mode in every language (1.2 to 1).
- Use the existing link color for small rust-orange text, which was too faint in both themes. The brand orange stays on
  borders, backgrounds and buttons. On a dark band the lighter link color applies in both themes.
- Show the focus ring on the theme and language buttons, and underline links inside sentences.
- Let keyboard users reach and scroll code samples and tables that are wider than the screen.
- Stop hiding the "Loading" panel of the seven embedded demos from screen readers, and announce its "Taking longer than
  expected?" link when it appears. The link now waits until the demo is on its way, and focus moves on instead of getting lost when the demo loads.
- Add "The Terms, in Plain English" to the Prompt Forge, and a short plain lead to five project pages that points to it.
- Add `tests/reader-access.test.mjs` to CI. It measures text contrast on every public page in both themes, except text
  over a gradient or picture, and checks the focus rings, wide areas and demo panels.
- Raise the asset budget of the Mermaid Theme Builder page from 640 to 700 KiB. The page had 92 bytes left and this adds 4 KB.
- `theme.css` and `app.js` are shared with AskJamie and Glee-fully. Some shared component colors change. Neither site uses
  those components today, and their own brand rules are unchanged.

## 2026-12-31: The About page describes a personal project

- Rewrite "Who's on the Hill", "Why the Hill exists" and the closing section of `/about/`. The page now calls OverKill
  Hill a hobby and continuing education in practical AI, as the LinkedIn page does, and no longer speaks of clients.
  Fiverr stays linked for paid work. The credentials are unchanged.
- Replace the two service pitches on the homepage, and drop "internal client work" from the introduction to `/projects/`.
- Link the two free downloads from the About page, the diagram sheet from the resource list of The First Diagram Is
  Usually a Liar, and the setup template from the capability transition page. The published essay keeps its wording.
- The British English, French, German and Spanish pages follow, with corrections to two mistranslated headings, the
  German page title and the Spanish degree name.

## 2026-12-31: Telling Forward, what's built and what isn't

- Say on `/projects/telling-forward/` that the public app preview has no service behind it, and add a table that separates what's
  in the repository from what's public or tested. The main button now goes to that table.
- Replace the row of six review states with a drawn path: the last two are alternative endings, not consecutive steps.
- Bring the principles, stage one and project details in line with the Telling Forward repository, and link ReFolDec.
- Refresh the project status record and both regional draft cards: the preview has no service connected.

## 2026-12-31: Agentic Endpoint Orchestration, corrections and a share card

- Correct the introduction, which said that none of the named products had been tried. OpenClaw and Hermes Agent already
  run on these computers, though not for this. Remove wording left over from before the first test.
- Put the permission check into the diagram and the layer table, explain why nothing is installed, credit more of what
  JetKVM and kvm-eye already do, and explain KVM, endpoint, conductor and MCP where they first appear.
- Give the page its own share card, and say in the page description, the project card and `llms.txt` that the first test
  failed.

## 2026-12-31: ReFolDec gets a project page

- Add `/projects/refoldec/`, a project page for the framework behind the diagramming and the writing projects: what the
  name means, the three engine pairs, one small worked example with a diagram, and a table of what exists and what
  doesn't. It uses the shared project layout, stylesheet and brand share image only.
- Link it from the Our Projects menu, the project shelf, the sitemap and `llms.txt`. Both regional draft catalogs carry the
  new card and keep their menus.
- Correct the Found-Ry page, which placed the ReFolDec framework in the FoundRy repository. It has its own.

## 2026-12-31: Same line endings on every computer

- Make LF the default line ending in `.gitattributes`, so a Windows checkout no longer shows unchanged files as modified.
  `tests/test-line-endings.py` checks it. No stored file changes its bytes.
- Name `process-map` in place of `bpmn-beta` on the French, German and Spanish project shelves, as in English.
- State in the translation guide that stale translations are reported but do not fail the check.

## 2026-12-31: FoundRy links follow its main branch

- Point the license link on the FoundRy project page, and two links in dated notes, at the FoundRy's `main` branch
  instead of a fixed commit. The linked files are unchanged.

## 2026-12-31: Validate each release once, and faster

- Validate each push to `main` once. `validate.yml` ran on its own and again inside `pages.yml`. The release still waits
  for the same checks, and pull requests, the schedule and manual runs are unchanged.
- Run two BrandGuard font cases at a time in each browser, with every case still required to report. Make the
  live-edge check's JavaScript import scan faster; its 112 tests drop from about 68 to 6 seconds.
- Add `scripts/measure-quality.mjs`, a manual Lighthouse and axe-core measurement of a built release.

## 2026-12-31: AGENTS.md matches the repositories it governs

- State which `AGENTS.md` rules are universal and how each OKHP3 repository carries them. Four of the guides no longer copy
  the sections, so the file no longer says they do.
- Describe both web application layouts, flat and `app/`, with their real workflow and build paths.
- Remove instructions that named archived scripts, a second `assets/downloads/` entry, and image counts that had gone stale.
- Mark `docs/cross-site-sync-plan.md` as history and point to `scripts/sync-foundation-files.py`.

## 2026-12-31: One source for the companion-app tokens

- Add the design tokens of Mermaid Theme Builder and BPMN for Mermaid to `assets/css/theme.css`, as one block between
  `@forge-tokens` markers. Both apps copy the block, so a token is edited here once. No page looks different.
- Raise the asset budget of the Mermaid Theme Builder page from 640 to 700 KiB. The token block adds 14 KB to the stylesheet
  (3 KB compressed), the merged site rules add about 28 KB, and the page had 92 bytes left.
- Merge the three versions of `theme.css` (OverKill Hill, Glee-fully Tools and AskJamie) into one file that all three
  sites can use. Each site keeps its own look through its brand scope. `docs/audit/theme-css-reconciliation-2026-12-31.md`
  lists every difference and what was done with it.
- Add `tests/test-forge-tokens.py` and run it in site validation. Record the rule in `AGENTS.md`, Section 2.2.

## 2026-12-31: Language switcher on phones

- Group the header controls at the right of the phone header on every page. They used to spread across the row, most
  visibly on tablets. Where a page has a language switcher, it comes first, set apart by a clearer divider.
- Make each language link at least 44 pixels tall in narrow windows and on touch screens, make the language menu opaque,
  and show a focus ring on the switcher and its links for keyboard users.
- Opening the language menu now closes the main menu, so the two no longer cover each other on a phone.
- Name the switcher in the language of the page on the German, Spanish and Mexican Spanish drafts. Screen readers used to
  hear "Language" there. The responsive browser check now covers the switcher's position and link size.

## 2026-12-31: The manifesto, recut

- Recut the twelve living principles on `/manifesto/`. The short lines stand alone again, and four ideas from earlier drafts
  are in: owned or orphaned complexity, wishes and protocols, designing for ambiguity, and tools that can't grow.
- Correct the page's own record. The bird grips the monitor, not the keyboard, and its eye is the only thing lit. The third
  prompt reads "Hill P³". The family section now says "often" and "much of that time" where it had overstated, and drops
  lines nobody could support. The original statement is unchanged. The refined version gets back four contractions from
  Jamie's original text.
- Stop claiming that every Council model scored itself lower than the architect did. The article no longer treats that as
  reproducible.
- Give the page a 1200 by 630 share image with accurate alt text, and stop loading Mermaid on a page with no diagrams. The
  standard content security policy is regenerated on the pages that share it. Inline links on the page are now visibly links.

## 2026-12-31: Discord in the footer

- Add the OverKill Hill P³ Discord invite to the Connect list in the shared footer, after YouTube, on every English page,
  the page templates and the en-GB draft. The other language pages keep their shorter Connect lists.

## 2026-12-31: Contact page matches Ko-fi

- Rewrite the Ko-fi section on `/contact/` to say what the Ko-fi page is for now: sharing what I learn, answering questions
  in the comments, and tips as a thank-you. Say that Custom GPTs were retired for most accounts in December 2026.
- Link Glee-fully's own Ko-fi page. The French, German and Spanish pages and both regional drafts carry the same change as AI
  translations, with no native review.

## 2026-12-31: The Framing Intelligent Futures page is clearer about what it was

- Say that the prototype is not affiliated, endorsed or commissioned. Describe its examples as questions answered from public sources, and drop the review and stock example.
- Correct the guide for agents, which called the page client work.

## 2026-12-31: A share image for the Mermaid Theme Builder page

- Give the page its own share image: one flowchart, half in Mermaid's default colors and half in the OKHP3 palette.
- Add a line to the builder's note, and link it to the article section on visual consistency.
- Remove two claims that no other tool themes Mermaid diagrams. Others now do.

## 2026-12-31: Skill links on the BPMN page

- Link each of the 15 skills in the BPMN for Mermaid table to its own page in the skills browser.
- Drop the planned submission to agentskills.io, because the standard takes no skill submissions. BP-SKILL is now
  described as an independent suite in the open Agent Skills format.
- Name VS Code in all of the page's platform lists.

## 2026-12-31: Where BPMN for Mermaid came from

- Name PathScrib-R and Flowpilot Scribbler on the BPMN for Mermaid page as the ancestors of the idea, not parts of the
  project, and link the PathScrib-R page.

## 2026-12-31: Mermaid community work on the BPMN page

- Add a Mermaid Community section to the BPMN for Mermaid page: five public contributions, each with a link and its status
  on December 31, 2026. It says that the project is independent and that the click-to-open code is another contributor's.
  It uses the shared stylesheet only.

## 2026-12-30: Agentic Endpoint Orchestration, first test results

- Report the first made-up-screens test on `/projects/agentic-endpoint-orchestration/`: the watcher failed its preset stop
  rule, with a false "done" in 5 of 28 sequences. The project record and both regional draft cards say so too, and point to the
  December 30 revision of the SHOAL brief.

## 2026-12-30: Agentic Endpoint Orchestration, a research concept

- Add `/projects/agentic-endpoint-orchestration/`, a project page for a research concept in the SHOAL family. It names no
  working system, tested hardware or measured result, and credits the products that already cover parts of the idea. It
  uses the shared project layout and stylesheet only.
- Link it from the Our Projects menu, the project shelf, the SHOAL page, the sitemap and `llms.txt`. Both regional draft
  catalogs carry the new card and keep their menus.

## 2026-12-31: Lighter pictures and a filled-in record

- Serve WebP pictures on the Found-Ry project page and the under-construction page, with the PNG files as fallback.
- Add the missing page launches and main releases from April to December 2026 to this file. Each one comes from the Git
  history, and its date is the local date on the commit, not the day it went live.
- Bring the repository layout, routes and image notes in `README.md`, and the capability list in `ROADMAP.md`, up to date.

## 2026-12-31: Credentials, questions and the GPT retirement

- Name the finished degree on the About page, link GitHub Discussions from the Contact page, and call Glee-fully a
  collection of personalizable tools.
- State the Custom GPT retirement as completed wherever the site mentions it.

## 2026-12-30: BPMN for Cookies, a story

- Add `/writings/bpmn-for-cookies/`, the story behind the cookie examples, with four of their pictures. It uses the shared
  article layout only. Its one crossed-out phrase is announced to screen readers.
- Link it from the Writings menu, the Writings page, both cookie pages, the sitemap and `llms.txt`.

## 2026-12-30: The BPMN pages follow version 0.4.0

- Update the BPMN for Mermaid page from version 0.2.0 to 0.4.0: the new keyword `process-map`, levels of detail,
  numbered steps, and what happens to `bpmn-beta`.
- Name `process-map` on both cookie pages, the project shelf, Mermaid Theme Builder and Skillz Forge. The published essay
  keeps its wording.
- Match the cookie example as reworded on the same day: the step now reads "Set the butter or margarine out to soften",
  in the text and in the missing butter picture. The playground links on the two-cookie page open the current text.

## 2026-12-30: Two Cookies, One Kitchen in the menu

- Add Two Cookies, One Kitchen to the Our Projects menu, after BPMN for Mermaid.
- Add a caption with a playground link under the missing butter picture of Cookies at Every Level.
- The regional drafts keep their menus. Their source record names the changed English pages.

## 2026-12-30: Cookies at every level

- Add `/projects/bpmn-for-mermaid/cookies-at-every-level/`, a child page of BPMN for Mermaid. It explains business
  process levels 1 to 4 with one cookie process, and shows a way around missing butter.
- Link it from the BPMN for Mermaid page, the two-cookie page, the sitemap and `llms.txt`. It uses the shared stylesheet
  only.

## 2026-12-30: The two cookies follow the chocolate chip example

- Match `/projects/bpmn-for-mermaid/two-cookies-one-kitchen/` to the chocolate chip example of the BPMN for Mermaid
  repository: the same four phases, step names and depth. The comparison now has 21 steps, still with four real
  differences, and both full processes open in the playground.

## 2026-12-30: Two cookies, one kitchen

- Add `/projects/bpmn-for-mermaid/two-cookies-one-kitchen/`, a child page of BPMN for Mermaid. It compares two cookie
  recipes as business processes, step by step, and combines them into one kitchen.
- Link it from the BPMN for Mermaid page, the sitemap and `llms.txt`. It uses the shared stylesheet only.
- The universe page now draws seven maps, because BPMN for Mermaid has a child page. Its browser test expects seven.

## 2026-12-30: The live check asks again before it fails

- Let `scripts/verify-live-edge.py` ask an address up to three times when the host answers 429, 500, 502, 503 or 504. Two
  publishing runs ended red on one such answer each, although both releases were live. A page that stays broken, is
  missing or has the wrong content still fails the run.

## 2026-12-29: Simpler story wording

- Simplify the origin story in the manifesto and the wording of the LifeTrkr page.

## 2026-12-27: Theme Builder roadmap follows its changelog

- Name v0.1 to v0.5 on the Mermaid Theme Builder page the way the app's changelog does. The old names and several
  features sat under the wrong version.

## 2026-12-27: PathScrib-R gets its real story back

- Rewrite `/projects/pathscrib-r/` as the origin record of the 2025 process diagram GPT and point it to BPMN for
  Mermaid. The page had described a fiction-writing concept. It stays out of search engines, and the "under
  construction" gate is gone.
- Correct the same description in `llms.txt`, `README.md`, `docs/capability-lineage.md` and the capability transition page.
- Add BPMN for Mermaid and Diagram Truth to `llms.txt`.
- Link BPMN for Mermaid, Mermaid Theme Builder and Diagram Truth to each other. The first and last show how the three
  fit. Theme Builder gets one line, because that page is at its size budget.

## 2026-12-27: 3 Years with ChatGPT joins the Writings

- Add `/writings/3-years-with-chatgpt/`, a permanent copy of the eight-part series Jamie Hill published on LinkedIn on
  November 18, 2025, with its eight pictures and a link to the original.
- Keep the ten source files beside the page in `writings/3-years-with-chatgpt/source/`. The release package does not
  publish that folder.
- Let the em dash check pass marked paragraphs on that one page, because a reprint keeps its original punctuation.

## 2026-12-26: Mermaid 13

- Move the self-hosted diagram runtime from Mermaid 12.2.0 to 13.0.0.
- Keep site styles from hiding or recoloring version 13 output, keep the universe map links working, and keep dark
  diagrams on the `classic-dark` theme.
- Teach the live-edge verifier to follow Mermaid 13 chunk loading, so the post-deploy dependency check stays complete.

## 2026-12-24: Mermaid Theme Builder v0.16.1

- Move the Theme Builder page, its status record and three regional status cards to v0.16.1, which fills the reference
  files of the skill family.
- Correct the Theme Builder page: what each color controls, which diagram types need a recent Mermaid, and which
  versions the exported code works in.

## 2026-12-24: Mermaid Theme Builder v0.16.0

- Move the Theme Builder page, its status record and three regional status cards from v0.15.0 to v0.16.0, which checks a
  Markdown document against the chosen destination. The installation examples still verify the published v0.14.0 tag.

## 2026-12-24: Project pages follow their repositories again

- BPMN for Mermaid: why the project exists, where a process, an agent skill and a run meet, which of four repositories
  owns what, and the state of version 0.2.0 (source and playground) and npm (still 0.1.1).
- Mermaid Theme Builder now describes the deployed v0.15.0 app, Mermaid 13 themes, site CSS, preserved diagram settings
  and the drift check. The installation examples still verify the published v0.14.0 tag.
- Skillz Forge and Skillz Shield: the process capture pathway as it works today, and Shield v1.1.0 on the GitHub Marketplace.
- Diagram Truth marks the Final Cut as published and links the reading edition and field guide.
- Refresh project status sources and correct the two Mermaid summaries in English and five regional versions.
- BPMN for Mermaid, SHOAL and the Mac Studio workbench: the project links are cards again. Their old classes had no
  style rules, so the links ran together as one paragraph.

## 2026-12-08: Safety of the [AI] Shoal

- Add `/projects/safety-of-the-ai-shoal/`, the SHOAL field guide page.
- Bring `/projects/infusing-a-soul/` up to December 8 and add it to the project shelf and the Our Projects menu.

## 2026-12-04: A Blueprint share card for the homepage

- Give the English homepage its Blueprint share card. Three more Blueprint pictures join the image folder and are not on
  a page yet.

## 2026-11-27: No more pop-up on the homepage

- Remove the Custom GPT transition dialog from the homepage and from the British English and Mexican Spanish
  drafts. The notice in the page stays.

## 2026-11-25: Mac Studio workbench upgrade skill

- Add a November 2026 section to `/projects/mac-studio-local-ai-workbench/` announcing `okhp3-local-ai-stack-upgrade`, the stack upgrade routine published as a downloadable Agent Skill in OKHP3/skillz, with links to its Skillz Forge catalog page, `.skill` bundle, install guide and source folder.
- Add a matching status-board row, an On This Page entry and a Build Your Own card, and the related page keywords. Refresh generated HTML and the search index.


## 2026-11-15: Connect MurderBird pages to Living Plates

- Add the v1.1 Living Plates entry point, interaction description, release links, and preserved v1.0 model-likeness limits to the project page.
- Connect the story and manifesto to the interactive reference art without changing their existing prose or media.
- Refresh generated HTML, search and universe data, project status, and the two regional draft project-card summaries.


## 2026-11-13: MurderBird: Uncaged project page closeout

- Record the owner's v1.0 closeout on `/projects/murderbird-uncaged/`: complete
  as a study, V37 exhibit live, final character likeness parked and not claimed.
- Add a dated "Since September" account sourced from the exhibit repository's
  V37 release record and CG assessment closeout, plus a lead-model credit.
- Give the page its own share card: a byte-identical copy of the exhibit's
  published `og-image.png`, with a provenance record beside it.
- Refresh the status registry, structured data, sitemap date, search index,
  and the CSP hashes that follow from the changed JSON-LD.

## 2026-10-04: An Atom feed for the writings

- Publish `/feed.xml`, generated from the English articles.

## 2026-10-01: Infusing a Soul

- Add `/projects/infusing-a-soul/`, a build journal.

## 2026-09-29: The Custom GPT retirement notice

- Add `/capability-transition/`, which says what happens to the Custom GPTs, and link it from the affected pages.

## 2026-09-29: The First Diagram Is Usually a Liar, the Final Cut

- Publish the Final Cut of `/writings/first-diagram-is-a-liar/`: the serialized argument as one case study.
- Add `/projects/diagram-truth/`, its interactive companion, to the project shelf and the menu.
- Merge v0.9, the process knowledge argument behind BPMN for Mermaid, earlier the same day.

## 2026-09-28: The First Diagram Is Usually a Liar, v0.6 to v0.8

- Add v0.6 on Notion as the documentarian, v0.7 on Replit's late arrival, and v0.8 on visual consistency and Mermaid
  Theme Builder.

## 2026-09-27: MurderBird: Uncaged

- Add `/projects/murderbird-uncaged/`. MurderBird production moved to its own repository on September 26, and
  this site keeps the published story and its delivery files.
- Add an Iron Verdict audio player to the MurderBird story (September 26).

## 2026-09-20: Mermaid 12 and self-hosted fonts

- Move the self-hosted diagram runtime to Mermaid 12.
- Serve the brand fonts from this site instead of Google Fonts.

## 2026-09-20: Skillz Forge address and Skillz Shield companion

- Move the existing Skillz Forge page to `/skillz-forge/`, preserving its
  content, catalog embed, and installation guide.
- Redirect `/projects/skillz/` to the new address, retaining bookmarked
  sections and query parameters when JavaScript is available.
- Add `/skillz-forge/skillz-shield/` with a shorter project overview, application
  embed, scanner scope, evidence limits, and integration links.
- Feature Forge and Shield as equal entries in the Our Projects menu and
  project shelf. Refresh search, sitemap, breadcrumbs, and universe navigation.
- Keep project-status and search checks working for projects outside
  `/projects/`, with regressions for navigation parity and legacy links.

## 2026-09-19: Replit task executor 1.2.0

- Preserve Replit planning and design while external agents own architecture,
  implementation, testing, and Git integration.
- Add finite task intake, revision-bound completion receipts, design acceptance,
  and a supported, authorized administrative return with concurrency guards.
- Record three analytical Foundry/Equilibrium review passes and visible
  development cases. Maturity remains draftable; native completion and cost
  savings are not established by these reviews.

## 2026-09-12: MurderBird v2 artwork

- Replace the older MurderBird artwork on the public pages and share cards. The historical galleries keep theirs.

## 2026-09-08: First Choice in the MurderBird story

- Add the First Choice video to `/writings/murderbird/`.

## 2026-09-05: The MurderBird story

- Add `/writings/murderbird/`, and give the homepage its MurderBird artwork and icon set.
- Add British English and Mexican Spanish drafts of the main pages, marked `noindex`.

## [Unreleased — 2026-09-03]

### Changed
- **CSP moved to enforcing mode** — the canonical generator now rejects
  Report-Only edge headers and missing/stale page policies. Regenerated
  `_headers`, `config/csp-policies.json`, and all 47 production page meta tags
  use `Content-Security-Policy`; the live route observation found and added the
  legitimate `okhp3.github.io` Skillz data endpoint to `connect-src`. See
  `docs/csp-enforcement-2026-09-03.md` for verification evidence and sibling
  site parity requirements.

## [Unreleased — 2026-09-04]

### Changed
- **Completed a bounded Notion-backed editorial pass** across `/writings/`,
  `/manifesto/`, and `/about/`. Corrected the `/writings/` featured-card
  release label from v1.0 to v0.5, confirmed the About voice and typo fixes
  already present, and left the proposed credentials grid pending owner
  sign-off. The review record is exported to
  `docs/editorial-review-2026-09-04.md`; no sibling-site files were changed.

## 2026-08-30: German and Spanish pages

- Add German and Spanish versions of the home, projects, about and contact pages. They are now drafts, marked `noindex`.

## 2026-08-25: French pages

- Add French home, projects, about and contact pages.

## 2026-08-08 to 2026-08-26: Four project pages

- Add `/projects/found-ry/` (August 8), `/projects/telling-forward/` (August 22) and `/projects/kierans-lifetrkr/`
  (August 26).
- Add `/projects/first-diagram-is-a-liar/` (August 26). It now redirects to `/projects/diagram-truth/`.

## 2026-07-15 to 2026-07-19: Chai Chasers and Skillz Forge

- Add `/projects/glee-fully-chai-chasers/` (July 15) and the first Skillz Forge page (July 19).

## 2026-06-25: Abrahamic Reference Engine in the menu

- Link `/projects/abrahamic-reference-engine/` from the site navigation.

## 2026-05-27: The Vault

- Add `/vault/`.

## 2026-05-24: The First Diagram Is Usually a Liar, v0.5

- Add Council-Assisted Scoring to `/writings/first-diagram-is-a-liar/`: each council member scores every submission
  against the seven-point rubric. Round 1 agrees on Copilot V1. Round 2 splits, and the architect stays with Claude V2.
- Add the model self-interviews. The release reported that all five scoring members rated their own
  submission lower than the architect did.
- Point the site-wide banner at the release.

## 2026-05-15: The First Diagram Is Usually a Liar, v0.3.3 and v0.4

- v0.3.3: record the closed public polls and publish the scoring debrief.
- v0.4: explain the Council of AIs, who sat on it and how its answers were combined.

## 2026-05-09 to 2026-05-13: Two project pages

- Add `/projects/bpmn-for-mermaid/` (May 9) and `/projects/mac-studio-local-ai-workbench/` (May 13).

## [Unreleased — 2026-05-04]

### Changed
- **Consolidated `assets/js/search.js` → `assets/js/app.js`** (Section 5). All search logic — overlay, dedicated `/search/` page, index loader, scoring engine, highlight/snippet rendering, keyboard shortcuts — now lives in a single JS file. Eliminates one HTTP request per page load across all 26 production pages.
- **Consolidated `assets/css/search.css` → `assets/css/theme.css`** (new OKH SEARCH section). All search styles — trigger button, overlay, panel, results, hint chips, `/search/` page — now live in a single stylesheet. Eliminates one render-blocking CSS request per page load. The runtime `ensureStyles()` fallback in `app.js` removed as redundant.

### Removed
- `assets/js/search.js` — deleted; content fully merged into `app.js`.
- `assets/css/search.css` — deleted; content fully merged into `theme.css`.
- `<script src="…/search.js">` tag stripped from all 26 live pages and all 16 source templates.
- `<link href="…/search.css">` tag stripped from all 26 live pages and all 16 source templates (42 files total).

---

## 2026-04-26: Mermaid Theme Builder

- Add `/projects/mermaid-theme-builder/`.

## [v0.3 — 2026-04-21] — The First Diagram Is Usually a Liar: Visual Edition

### Added
- **v0.3 Visual Edition section** (`#visual-edition`) — deck-is-live framing, key quote pull-quote, What v0.3 Adds list, Public Scoring Bracket, and three-lane scoring model overview.
- **Poll Schedule table** (`#poll-schedule`) — seven-row schedule covering April 21 through post-close debrief (v0.3.1.1 through v0.3.3).
- **Scoring Model section** (`#scoring-model`) — three-lane grid: Audience Scoring, Architect Scoring (seven-point rubric), and Council-Assisted Scoring.
- **V1 First-Pass Diagram gallery** (`#v1-diagrams`) — seven diagram cards with quick-reads and confirmed Mermaid.ai live links for all seven models (Copilot, Claude, ChatGPT, Perplexity, Gemini, Notion, Replit).
- **V2 Revised Diagram gallery** (`#v2-diagrams`) — eight diagram cards including ChatGPT V2 Pro, with confirmed Mermaid.ai live links for all eight.
- **Deck download section** (`#v03-deck`) — Square and Wide formats each with PDF and PPTX links to the public GitHub repository.
- **v0.3 High-Resolution Field Guide section** (`#v03-field-guide`) — four heat guide cards linking to dedicated field guide pages.
- **Four new static heat guide pages** — `v03/v1-heat-a/`, `v03/v1-heat-b/`, `v03/v2-heat-a/`, `v03/v2-heat-b/` — each with poll question, competitor quick-reads, Mermaid.ai links, back-to-article navigation, and a separate Mermaid referral CTA.
- **v0.3 Field Guides sidebar widget** — fourth sidebar widget listing all four heat guide pages.
- **New CSS classes** — `.schedule-table`, `.scoring-lanes`/`.scoring-lane`, `.diagram-gallery`/`.diagram-grid`/`.diagram-card`, `.download-options`/`.download-format`, `.heat-guide-grid`/`.heat-guide-card`, `.heat-guide-hero`, `.heat-actions`, `.mermaid-cta` — all using OKH design tokens.

### Updated
- Article version throughout: `v0.2` → `v0.3` (eyebrow, subtitle, protoform notice, sidebar badge, meta tags, JSON-LD `dateModified`).
- Protoform notice: removed coming-soon language; updated to v0.3 Visual Edition Live summary.
- Article banner: Mermaid hook → Visual Edition hook, link target `#what-mermaid-actually-is` → `#visual-edition`.
- JSON-LD `dateModified`: `2026-04-16` → `2026-04-21`.
- CSS cache-bust: `?v=14` → `?v=15`.
- TOC sidebar: seven new entries added (Visual Edition, Poll Schedule, Scoring Model, V1 Diagrams, V2 Diagrams, v0.3 Deck, Field Guide).
- About This Article sidebar widget: updated to reference v0.3 additions.
- Site-wide announcement banner on 19 pages: `"Updated v0.2: …Plus: Mermaid.ai explained →"` → `"v0.3 Visual Edition: The First Diagram Is Usually a Liar →"`.
- Home page article card blurb updated to reference v0.3 Visual Edition and scoring bracket.
- Writings index article card blurb updated to reference v0.3 Visual Edition.

---

## [v0.2 — 2026-04-16] — The First Diagram Is Usually a Liar

### Added
- **"What a Mermaid Diagram Actually Is"** — new section (`#what-mermaid-actually-is`) establishing that Mermaid is a text syntax, not an AI format. Includes raw code example and the Notepad test.
- **"Mermaid the Syntax vs Mermaid.ai the Platform"** — new section (`#mermaid-syntax-vs-platform`) disambiguating the open-source JS library from the commercial AI product. Reframes the council comparison.
- **"The One That Should Have Won"** — new section (`#one-that-should-have-won`) covering Mermaid.ai's premature rendering failure and the Think Mode product recommendation.
- **Replit** added to the council scorecard in the article body (was already in sidebar).
- **LinkedIn Post v0.2** artifact card — Mermaid.ai, premature rendering, and the missing Think Mode.
- **LinkedIn Comment v0.2** artifact card — Mermaid syntax vs Mermaid.ai platform clarification.

### Updated
- Article version throughout: `v0.1` → `v0.2` (eyebrow, subtitle, protoform notice, sidebar badge, meta tags, JSON-LD schema description).
- Read time: `~12 min` → `~18 min`.
- JSON-LD `dateModified`: `2026-04-10` → `2026-04-16`.
- CSS cache-bust: `?v=9` → `?v=10`.
- TOC sidebar: three new entries added (What a Mermaid Diagram Is, Mermaid vs Mermaid.ai, The One That Should Have Won).
- About This Article sidebar widget: updated to reflect v0.2 additions.
- Site-wide announcement banner on 19 pages: `"New: …ROY, Mermaid, and a Council of AIs →"` → `"Updated v0.2: …Plus: Mermaid.ai explained →"`.
- Home page article card blurb updated to reference v0.2 content and Mermaid.ai.
- Writings index article card blurb updated to flag Mermaid.ai exclusion.

---

## [Unreleased]

### Added
- **Cross-repo foundation alignment** — re-established the original design intent that `assets/css/theme.css`, `assets/js/app.js`, and `assets/js/mermaid-init.js` ship byte-identically across `overkillhill.com`, `glee-fully.tools`, and `askjamie.bot`. New `SHARED UTILITIES` section in `theme.css` (margin scale `.mt-1/2/3/4/075` + AskJamie-style `.u-mt-sm/md/lg/xl` aliases + `.u-flex-center`, `.u-opacity-90`, `.img-fluid`, `.img-constrained`). Brand-neutral header on `mermaid-init.js`. Drop-in canonical files for both sibling repos staged at `dist/sync/` with full `MIGRATION.md`.
- **Internal search engine** — new `/search/` results page plus a sitewide `Ctrl/Cmd+K` (or `/`) overlay injected into the primary nav of every page via `assets/js/search.js`. Results highlight matched terms, support category filters, and link directly to article sections.
- **Per-section deep-link indexing** for `/writings/first-diagram-is-a-liar/` — 23 article sections now individually searchable (e.g. searching "ROY", "council", or "mermaid" returns specific in-article anchors, not just the parent page).
- `assets/scripts/build-search-index.py` — re-runnable Python script that walks all `*.html`, skips `noindex`, and produces `assets/search-index.json` (39 entries).
- `assets/css/search.css` — overlay + results-page styles using OKH design tokens.
- New artifact cards: **LinkedIn Post v0.3.2** and **LinkedIn Comment v0.3.2** in `#artifacts`.

### Updated
- **`sitemap.xml`** — rebuilt with all 18 indexable URLs (previously 8). Now includes the `/writings/` hub, both other writings, all four v03 field guides, the Mermaid Theme Builder project, and `/search/`.
- **`robots.txt`** — explicit allow opt-ins for GPTBot, ChatGPT-User, OAI-SearchBot, Google-Extended, ClaudeBot, anthropic-ai, PerplexityBot, CCBot, Applebot-Extended, Bytespider. Crawl-delay 10 for AhrefsBot and SemrushBot. `Disallow: /404.html` added.
- **`site.webmanifest`** — fixed (was previously empty `name`/`short_name` and pointed at non-existent root favicons). Now includes name, short name, description, scope, dark theme color #111827, and correct `/assets/img/favicons/` icon paths including 192/512 maskable variants.
- **JSON-LD `SearchAction`** on 18 pages — phantom `https://overkillhill.com/?s={search_term_string}` replaced with the real `https://overkillhill.com/search/?q={search_term_string}` pattern.

### Planned (deferred follow-up)
- BreadcrumbList JSON-LD on article + project + heat pages
- Sitewide Organization JSON-LD with `sameAs` social links
- `og:type=article` and `article:published_time` on writings pages
- Per-page landscape (1200×630) Open Graph images
- `prev`/`next` `rel` links across the four v03 field-guide pages
- "Recent Writings" home-page block surfacing magnus-saga and biases-as-constants

## [Unreleased — May 2026 forensic audit pass]

### Added (sixth backlog sweep — 2025/2026 modernization, 2026-05-03 late)
- **Modern security headers** (`_headers`):
  - `Cross-Origin-Opener-Policy: same-origin` (Spectre-class isolation, MDN 2024+ baseline)
  - `Cross-Origin-Resource-Policy: same-origin` site-wide, with `/assets/img/*` overridden to `cross-origin` so LinkedIn / Twitter share-card crawlers can still fetch `og:image`
  - `Origin-Agent-Cluster: ?1` for stronger Chromium process isolation
  - `Permissions-Policy` expanded from 4 to **27** directives — comprehensive 2026 deny-by-default surface
- **Speculation Rules API** (Chrome 121+) on all 26 pages — moderate-eagerness prefetch of internal links for instant navigation, with sensible exclusions (`rel=nofollow`, asset/PDF URLs)
- **Skip-link as first `<body>` child on all 26 pages** — WCAG 2.4.1 baseline; `.okh-skip-link` is visually hidden until focused, then slides in with brand colors and brand-orange focus ring
- **Comprehensive `prefers-reduced-motion` rule** in `theme.css` — disables ALL animations/transitions/scroll-behavior, plus targeted overrides for `.brand-stripes` and `.reveal-on-scroll`. WCAG 2.3.3 baseline
- **`<meta name="color-scheme" content="dark light">`** on every page (was on 3, now on 26) — proper UA dark/light hint
- **`<link rel="preconnect" href="https://cdn.jsdelivr.net" crossorigin>`** + **`<link rel="modulepreload">`** for mermaid ESM on all 6 diagram pages — eliminates render-blocking discovery for the mermaid module
- `assets/scripts/modernize_pages.py` — idempotent page modernizer with `--check`; wired into CI
- `assets/scripts/move_orphans_to_library.py` — orphan-asset detector + archiver with `--check`; wired into CI
- CI workflow now runs **5** validators (was 3) — modernization-drift and orphan-presence both gate merges

### Fixed (sixth sweep — caught by post-build code review)
- **Skip-link duplication**: pre-existing legacy `.skip-link` (hardcoded `#111827` colors, no brand identity) was on all 26 production pages. The new `.okh-skip-link` insertion left both in place — two consecutive "Skip to content" links would have shown to screen-reader users. Modernizer now detects the legacy form and either replaces it (first run) or removes the duplicate (re-run after the new one is already there). Legacy CSS rule deleted from `theme.css`.

### Changed (sixth sweep)
- **123 MB of orphan brand imagery archived** to `assets/img/library/` — live image tree shrank from 140 MB → 16 MB (-89%). All 98 unreferenced files preserved as a media kit (with `assets/img/library/README.md` documenting disposition options); production deploys won't carry the dead weight
- All 16 templates regenerated to pick up the new `<head>`/`<body>` hygiene
- Search index refreshed (no field deltas — body extractor strips `<script>`/`<nav>`/`<footer>`, so the new `speculationrules` script and skip-link don't bleed into search bodies)

### Added (fifth backlog sweep, 2026-05-03 late)
- `.gitignore` — covers Python `__pycache__`, `*.pyc`, editor cruft, OS junk, build dirs (none of this was being ignored before; first commit could have leaked `__pycache__` from the new scripts)
- `CONTRIBUTING.md`: added a "Validation before you commit" section with the three CI commands, so contributors know what gates merges
- `alt=` attributes on the 3 inline `<img>` tags inside Mermaid node strings on `writings/first-diagram-is-a-liar/v03/v2-heat-b/` (defensive — Mermaid may strip them, but they're correct in the source either way)

### Reported (action requires user decision — NOT executed)
- **125 MB of orphan brand imagery** detected in `assets/img/` — 53 PNGs + 49 WebP siblings totaling 124 MB across 103 files, none referenced by any HTML/CSS/JS/JSON/MD on disk. Breakdown: 94 MB wide-format hero/background variants, 28 MB square sentinel/avatar variants, 1 MB other. Did **not** delete (per AGENTS.md "Ask before large refactors") — operator should choose: (a) move to `assets/img/library/` archive subdir to retain as a media kit, or (b) delete to shrink deploy. Re-run detection: `python3 -c "..."` block in this audit pass.

### Added (fourth backlog sweep, 2026-05-03 evening)
- `_headers`: more-specific `/assets/search-index.json` rule with `max-age=300, must-revalidate` so the rebuilt index isn't trapped behind the 1-year `/assets/*` immutable cache (browsers will see search updates within 5 min, not 1 year)
- `extract_templates.py --check`: now exits non-zero on **any** template drift (not just conformance violations), aligning CI gating semantics with `validate_site.py` and `build_search_index.py --check`. Caught real drift on first run — 16 templates were stale because the third-pass `rel="author"` injection and `universe/` HMT label fix never reached the extracted templates
- Regenerated all 16 templates from current source pages
- `README.md`: added a CI section pointing at `.github/workflows/validate.yml`

### Fixed (fourth sweep)
- All 16 extracted templates were silently stale w.r.t. source pages (no diagnostic before this sweep)
- `assets/search-index.json` would have been trapped in 1-year immutable cache after every rebuild — defeats the purpose of CI re-running the index builder

### Added (third backlog sweep, 2026-05-03 PM)
- `assets/scripts/build_search_index.py` — refreshes `assets/search-index.json` against current HTML; preserves hand-curated anchor entries; supports `--check` for CI
- `.github/workflows/validate.yml` — CI workflow running `validate_site.py`, `extract_templates.py --check`, and `build_search_index.py --check` on every push / PR (closes "wire validators as a pre-commit hook or GitHub Action" from Recommended Next Pass)
- `<link rel="author" href="/humans.txt" />` on all 26 pages — gives `humans.txt` proper machine-discoverable provenance per the humanstxt.org convention
- 8 missing pages now indexed for site search: `/found-ry/`, `/prompt-forge/`, `/projects/abrahamic-reference-engine/`, `/projects/hometools/`, `/projects/pathscrib-r/`, `/projects/un-nocked-truth/`, `/writings/biases-as-constants/`, `/writings/magnus-saga/` (47 entries total, was 39)

### Fixed (third sweep)
- `universe/index.html` HomeTools sub-system labels: `HMT02/HMT03/HMT04` nodes were all displaying `"HMT01 — …"` (copy-paste typo); now show their correct codes
- `assets/search-index.json` was stale — home entry body still quoted the pre-soften "⚠ Active build zone" eyebrow; refreshed against current HTML, 42 field/entry changes

### Added
- `_headers` (Cloudflare/Netlify-style) — full security header set: HSTS preload, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy, plus a real-deps-aware **Content-Security-Policy-Report-Only** (allows GA gtag, Google Fonts, jsdelivr Mermaid, and the 67 inline scripts the site actually uses)
- `assets/templates/` — 16 stripped layout templates derived from every unique page layout, with placeholder tokens, live nav/footer, root-relative asset paths, and a `README.md` index (see `assets/scripts/extract_templates.py`)
- `.well-known/security.txt` — RFC 9116 disclosure contact
- `humans.txt` — credit + stack file
- `llms.txt` — structured site map for LLM consumers (especially on-brand for a Promptcraft site)
- `assets/scripts/png_to_webp.py` — Pillow-based bulk converter (PNG ≥200 KB → WebP at q=82, method=6)
- `assets/scripts/picture_upgrade.py` — wraps `<img>` in `<picture>` with WebP source + PNG fallback
- `assets/scripts/cache_bust.py` — appends `?v=<sha256[:8]>` to local CSS/JS refs
- `assets/scripts/extract_templates.py` — BeautifulSoup template extractor with idempotent `--check` conformance asserts
- `width`/`height` attributes on every remaining `<img>` (CLS = 0)

### Changed
- Favicon redesign: brighter teal/copper raven on cream circular vignette, regenerated at every required size from a 1024 px source. Old 2.4 MB unreferenced `favicon.svg` removed (~3.6 MB net favicon savings)
- Theme color migrated to brand espresso `#2a2320` in `site.webmanifest` and the `theme-color` meta on all 26 pages
- Bulk PNG → WebP conversion: **123.9 MB → 11.4 MB (-91%)** across 55 images
- `assets/js/mermaid-init.js` rewritten to lazy-render via `IntersectionObserver` (rootMargin 400 px)
- Homepage eyebrow softened: ⚠ "Active build zone" → ⚙ "Forge in motion — actively iterated, not under construction"
- Standardized email to `contact@overkillhill.com` everywhere
- `robots.txt` now disallows `/assets/templates/` for every crawler group
- `sitemap.xml` lastmod bumped to 2026-05-03 across the board

### Fixed
- 404.html `@overkillhillp3` → `@OverKillHillP3` Twitter handle case
- under-construction.html missing `twitter:site` / `twitter:creator` added
- 4 images missing `width`/`height` causing potential CLS

### Deferred (intentional)
- Header/footer dedup (would introduce a build step — separate scoped task)
- Notion-backed editorial review (no agent access)
- CSP enforcement flip — completed 2026-09-03 after local route-wide
  verification; see `docs/csp-enforcement-2026-09-03.md`
- `git push` (operator action)
- Device QA for new favicon (operator action)

---

## [Current Public Baseline]

### Established
- Core brand README
- Public website source for overkillhill.com
- Writings section and related feature pages
- Public-facing companion pages for ecosystem properties including Glee-fully and AskJamie

### Notes
- This repository serves as the main public source for the OverKill Hill web presence and brand artifacts.

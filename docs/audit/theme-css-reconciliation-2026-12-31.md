# One theme.css for three sites: 2026-12-31

`assets/css/theme.css` had drifted into three versions since commit `0ee6bc8`. This record lists the differences and
what was done with each, as `docs/adr/0001-shared-runtime-compatibility.md` and the 2026-10-13 handoff ask.

**Scope:** `theme.css` only. The CI pins in `validate.yml` did not move with this work. They moved later, together with
`app.js` and `mermaid-init.js`, in [the 2026-12-31 release record](foundation-release-2026-12-31.md).

**Compared revisions:** Glee-fully Tools `8711b92`, AskJamie `7f3cb33`, and OverKill Hill `main` plus the token block.

## How a difference is kept apart

A rule that must apply to one site ends in `:where(.glee-main *, .askjamie-main *)` or its opposite. `:where()` adds no
specificity, so the rule ranks exactly as the plain selector would.

## Differences and decisions

| Area | OverKill Hill | Siblings | Decision |
| --- | --- | --- | --- |
| Header navigation text | Mixed case, gray, medium weight | Uppercase, wider spacing, site accent for the current page | Both kept, by scope |
| Dropdown open and close | Follows `aria-expanded` | Opens on hover and focus only | `aria-expanded` rules apply to OverKill Hill only, because the sibling scripts do not set that state on dropdowns |
| Dropdown panel color | Follows the theme surface | White, with dark links in both schemes | Both kept, by scope |
| Dropdown and mobile menu height | Limited to the window, scrolls | No limit (Glee-fully); limited on mobile (AskJamie) | OverKill Hill's limit for all. A menu taller than the window can now be scrolled |
| At exactly 768 px wide | Menu items are listed inline | A hidden hover dropdown inside the mobile menu | OverKill Hill's boundary for all |
| AskJamie mobile menu | Not present | 44 px touch targets, full-width items | Added, AskJamie scope. `nowrap` left out so enlarged text can wrap |
| Mermaid blocks | Rules skip a rendered `svg` and nodes with their own fill | Rules apply to all | OverKill Hill's. No change measured on the sibling diagrams |
| Reveal on scroll | Animates on `.is-visible` | Glee-fully animates on `.is-reveal-animate` | Both already scoped |
| Glee-fully transition link | Not present | `.glee-transition-link` | Added, Glee-fully scope |
| AskJamie Universe page | Not present | High-contrast (forced colors) map, stable button and list sizes | Added, AskJamie scope |
| AskJamie BrandGuard focus, touch and text-spacing rules | Not present | Focus rings, 44 px targets, full-width actions at 340 px and below | Added, AskJamie scope |
| AskJamie BrandGuard line-count reservations | Replaced by the local font policy | About 100 `min-height` and letter-spacing rules for single widths | Both kept. The page's `<html>` tag picks one. See below |
| MurderBird story hero | Short version | Older, longer version | OverKill Hill's. The siblings have no such page |

## BrandGuard pages on AskJamie keep their look

OverKill Hill's stylesheet already carried a new font policy for these 14 pages: show the system font unless the local
brand fonts are ready before the first paint. AskJamie's pages load Google Fonts, and AskJamie has a test that says no
local font files are published there. The two policies can't both apply to one page.

A page that loads Google Fonts now says so with `<html data-brandguard-fonts="google">`, and the font policy skips it.
AskJamie sets this on its BrandGuard pages, so they look the same as before. To move a page to the local font policy
later, remove the attribute and add `assets/js/brandguard-fonts.js`, its loader in `app.js` and the font files.

## Checks

- Computed styles of every element, before and after, in light and dark at 390 and 1280 px: 8 Glee-fully pages and 7
  AskJamie pages. The menu height limit changed, and on AskJamie at 390 px long menu items can now wrap.
- Open dropdowns at 769, 900 and 1280 px and open mobile menus at 320 and 390 px look identical on both sites. At 768 px
  they differ as listed above.
- `tests/test-brandguard-font-browser.mjs` passes for all 14 BrandGuard pages without the attribute, in Chromium.
  WebKit runs in CI.
- With the attribute, the hub and three case pages were compared at 320, 350, 360, 390, 400 and 900 px in light mode. Only
  the menu height limit and the wrapping of long menu items changed.
- `tests/test-ask-reflow-browser.mjs` now checks that each site keeps its own navigation style.

## Bringing a site up to date

Glee-fully Tools and AskJamie carry `scripts/sync-theme-css.py`. It copies this file from one exact commit and records
which one. A weekly workflow runs it and opens a pull request when the file changed. Don't use
`scripts/sync-foundation-files.py` for `theme.css` on those sites, because it doesn't write that record. The last line of
`theme.css` must stay last. The script uses it to notice a file that was cut short.

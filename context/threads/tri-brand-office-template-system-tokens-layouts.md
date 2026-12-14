---
title: "Tri-Brand Office Template System: Tokens, Layouts and Production Order"
primary_topic: "Brand-correct PowerPoint, Word and Excel templates for OverKill Hill P3, AskJamie and Glee-fully"
source_platform: "Claude (via Notion capture record)"
capture_mode: "export-excerpt"
completeness: "partial"
extraction_depth: "balanced"
requested_extraction_depth: "balanced"
source_title: "Tri-Brand Office Template System (PPTX/DOCX/XLSX)"
source_date: "2026-06-14"
source_time_context: "Thread dated 2026-06-14, captured 2026-06-14; capture record last edited 2026-06-18"
source_locator: "Private Notion capture record retained in the user's own records; URL withheld"
retention_decision: "public-safe"
source_independence: "pass"
generated_at: "2026-12-12T20:46:30Z"
schema_version: "2.0"
artifact_type: thread-context-extract
---

# Tri-Brand Office Template System: Tokens, Layouts and Production Order

## Introduction

This Claude thread built one Office template standard for all three OKHP3 public brands (OverKill Hill P³, AskJamie and Glee-fully) so any slide deck, document or workbook comes out brand-correct without re-specifying colors and fonts each time. The governing rule is that `assets/css/theme.css` is the source of truth: templates validate against the CSS, never the other way around. The thread extracted exact tokens from that stylesheet and the three home pages, locked a web-font to Office-font substitution map, isolated each brand's palette to stop cross-brand color contamination, and produced nine template files (three PowerPoint, three Word, three Excel).

**The nine binary templates are not in this repository, and this promotion does not regenerate them.** What is preserved here is the specification: tokens, font substitutions, stripe stacks, layouts per file type, and the production order. That is enough to rebuild the set.

## Extraction profile

- **Requested depth:** not specified; promotion of an existing capture.
- **Selected depth:** balanced.
- **Selection basis:** default.
- **Profile changes:** added a verification pass of every captured hex value and web font against the current `theme.css`.
- **Focus areas:** the token table, font map, stripe stacks, per-format layouts and the sequencing rule.
- **Must preserve:** every token value, every font pair, and the layout list for each file type.
- **Safe exclusions:** capture-status boilerplate, a placeholder thread link and private workspace links.
- **Coverage rule:** the capture record is short; every section was assessed and its substance retained.
- **Not carried forward:** the original Claude turns, the nine binary files, and private workspace URLs.
- **Source-independence test:** pass for the specification; blocked for the binary deliverables, which were not supplied.

## Coverage accounting

| Material class | Assessed | Retained | Compressed | Omitted with reason | Missing or unavailable | Notes |
|---|---:|---:|---:|---:|---:|---|
| Turns or turn groups | 3 | 0 | 3 | 0 | 3 | Reconstructed from the capture's three-step thread arc. |
| Rich elements | 5 | 4 | 0 | 0 | 1 | Token table, font map, stripe stacks and deliverable spec retained; the nine binaries are missing. |
| Decisions and alternatives | 4 | 4 | 0 | 0 | 0 | All four key decisions retained. |
| Reusable assets | 4 | 4 | 0 | 0 | 0 | Token table, font map, stripe stacks, layout spec. |

## Source synopsis

The thread ran in three steps (stated). First, brand identification: Claude fetched the three live sites, then the user supplied the canonical `theme.css` and all three `index.html` files, which upgraded the work from inferred branding to exact token extraction. Second, PowerPoint: a five-slide deck per brand, first built from web inference, then rebuilt against the exact CSS variables. Third, Word and Excel: with the approved decks as the reference, three documents and three workbooks were generated and reported as validated with zero errors.

The capture positions the system downstream of the Mermaid Theme Builder design system and describes it as an artifact-production standard that any agent in the user's AI working group can follow (stated).

## Turn ledger

| Turn | Role | Role confidence | Boundary evidence | Content elements | Summary |
|---|---|---|---|---|---|
| T001 | user / assistant | low | Capture "Thread arc" step 1 | E001, E002 | Brand identification and exact token extraction from the supplied CSS and HTML. |
| T002 | user / assistant | low | Capture "Thread arc" step 2 | E003 | Five-slide PowerPoint per brand, rebuilt against exact tokens. |
| T003 | user / assistant | low | Capture "Thread arc" step 3 | E003 | Word and Excel derived from the approved decks. |

## Content element ledger

| Element | Turn | Type | Owner | Fidelity | Source locator | Destination reference | Catalog action |
|---|---|---|---|---|---|---|---|
| E001 | T001-T003 | file | assistant | text-extracted | Private Notion capture record, Chat Threads database, captured 2026-06-14; URL withheld | This extract | retain |
| E002 | T001 | table | assistant | verbatim | Token table, font substitution map and stripe stacks inside the capture | Reusable methods and assets, below | retain |
| E003 | T002-T003 | list | assistant | verbatim | Deliverable layout list inside the capture | Reusable methods and assets, below | retain |
| E004 | T002-T003 | file | assistant | referenced-not-supplied | Nine template files (3 PPTX, 3 DOCX, 3 XLSX) produced in the thread | none | flag-missing |
| E005 | all | file | unknown | referenced-not-supplied | Original Claude thread; the capture holds only a placeholder link | none | flag-missing |

## Normalization exceptions

- The supplied material is a short capture record of the thread, not the thread itself. Turn boundaries are inferred from the capture's three-step arc, so every turn is low confidence.
- Hex values are normalized to uppercase as the capture wrote them; color names in the token table are the capture's own labels.
- The capture lists twelve linked extract pages; they were not re-read for this promotion.

## Value inventory

| Area | Extracted value | Claim class | Source support |
|---|---|---|---|
| Purpose | One governable standard so slides, docs and sheets render brand-correct without re-specifying tokens. | stated | E001 |
| Context and constraints | Brand web fonts are not guaranteed on desktop Office, so substitution is required. | stated | E001, E002 |
| Reasoning and alternatives | Inferred branding was replaced by exact CSS token extraction. | stated | E001 |
| Decisions and outcomes | CSS is the source of truth; PPTX first, then DOCX and XLSX; palettes isolated per brand. | stated | E001 |
| Reusable assets | Token table, font map, stripe stacks, per-format layout spec. | stated | E002, E003 |
| Verification | Every captured hex value and web font still appears in the current `theme.css` as of 2026-12-12. | inferred (repository check, not a per-variable mapping audit) | `assets/css/theme.css` |

## Decisions and rationale

- **Source of truth is `theme.css`** (stated). Templates validate against the stylesheet. When the CSS changes, the templates change, not the reverse.
- **Production order: PowerPoint first, then Word and Excel** (stated). Build the deck from the CSS reference, get approval, then derive the document and workbook from the approved deck so all three formats inherit one approved interpretation.
- **No cross-brand color contamination** (stated). Each brand's palette is isolated; a template never borrows another brand's accent.
- **Office-safe font substitution is mandatory** (stated). Fredoka, Baloo 2 and Alfa Slab One are not guaranteed on desktop Office, so every template declares a safe heading and body pair.

## Actionable handoff

- **Current state:** specification preserved here. The nine binaries exist only in the original thread's outputs, if they still exist at all; no repository holds them. The capture's note to commit them to `OKHP3/mermaid-theme-builder` or a dedicated `OKHP3/brand-templates` repository was never carried out.
- **Resume point:** decide the home repository, then either recover the nine files or rebuild them from this specification.
- **Required context:** this extract and the current `theme.css`.

| Action | Owner | Status | Dependencies | Evidence or acceptance condition |
|---|---|---|---|---|
| Choose a home for the template binaries (Mermaid Theme Builder repo or a dedicated brand-templates repo) | user | proposed | none | Home repo named. |
| Recover or rebuild the nine templates from this spec | user / agent | proposed | Home repo | Nine files committed; each opens cleanly and matches the token table. |
| Re-run a token audit against `theme.css` before any rebuild | agent | proposed | none | Each template color maps to a named CSS custom property. |
| Optional: a unified master file with all three brands as slide masters | user | proposed | Rebuilt PPTX set | One master file with three slide masters. |
| Optional: a one-page brand-token reference card per brand | user | proposed | none | Three cards produced. |
| Optional: a reusable prompt that points any agent at these templates | user / agent | proposed | Home repo | Prompt committed beside the templates. |

## Reusable methods and assets

### Canonical brand token table (verbatim from E002)

| Token | Glee-fully | AskJamie | OverKill Hill P³ |
|---|---|---|---|
| Accent 1 | #D94F63 coral | #2D6F7E teal | #C46A2C orange |
| Accent 2 | #2D6F7E teal | #3C8EA1 light teal | #E6A03C amber |
| Foreground | #2E2B29 | #2E2B29 | #2A2320 espresso |
| Muted | #6B5E57 | #6B6B6B | #6B7280 |
| Paper / background | #F6F2EE | #F6F2EE | #F6F2EE |
| Surface | #FFFDFA | #FDFBF7 | #FFFFFF |
| Table header | teal background, white text | teal background, white text | dark-teal background, amber text |

### Font substitution map, web to Office-safe (verbatim from E002)

| Brand | Web heading | Office heading | Web body | Office body |
|---|---|---|---|---|
| Glee-fully | Fredoka | Trebuchet MS | Open Sans | Calibri |
| AskJamie | Baloo 2 | Georgia | Open Sans | Calibri |
| OverKill Hill P³ | Alfa Slab One | Impact | DM Sans | Calibri |

### Brand stripe stacks (verbatim from E002)

| Brand | Stripe order |
|---|---|
| Glee-fully | gold #F3B932, orange #D35B2D, rust #9E3B2E, teal #2D6F7E, navy #0D2B3A |
| AskJamie | deep teal #007C84, aqua #76B2BA, cream #F5EAD9, beige #D5BA9A, mocha #69584C |
| OverKill Hill P³ | teal #1C3A34, olive #676A2C, ochre #A06E28, rust #5B3A27, espresso #2A2320 |

The OverKill Hill stripe stack matches the foundation colors in [`brand-styles/profiles/overkill-hill.yaml`](../../brand-styles/profiles/overkill-hill.yaml).

### Layout specification per file type (from E003)

| Format | Per brand | Layouts and components |
|---|---|---|
| PowerPoint (.pptx) | 5 slides | Title; Section Header; Content plus Callout; Two-Column; Closing / CTA |
| Word (.docx) | 1 template | Cover page; branded H1 to H3 styles; styled tables (brand header, alternating rows); bullet lists; left-border callout; running header and footer with page numbers |
| Excel (.xlsx) | 3 sheets | Cover / instructions; Data Table (header styling, alternating rows, SUM totals); Dashboard (KPI cards linked by live formulas, reported zero formula errors) |

### Production order

1. Read tokens from `theme.css` (and the brand's home page for usage context).
2. Build the five-slide PowerPoint per brand from those tokens.
3. Get approval on the decks.
4. Derive the Word and Excel templates from the approved decks.
5. Validate each file opens without errors and that no brand borrows another brand's colors.

## Open questions and limits

- Where do the template binaries live? (unresolved)
- Should the deliverables be distributed as editable templates (.potx, .dotx, .xltx) or as the plain .pptx, .docx and .xlsx files the thread produced? The capture names only the plain formats. (unresolved)
- The token table maps role names (Accent 1, Muted, Surface) to hex values but does not name the CSS custom property behind each one, so a stylesheet rename would not be caught automatically. (unresolved)
- The original thread and the nine files are unavailable (E004, E005).

## Rehydration test

| Test | Result | Evidence or gap |
|---|---|---|
| A reader can explain the objective without the source platform | pass | Introduction and Source synopsis. |
| Decisions and consequential rationale are recoverable | pass | Decisions and rationale. |
| Current state and next action are unambiguous | pass | Actionable handoff. |
| Retained assets are available or missing assets are explicitly cataloged | pass | E002 and E003 retained; E004 and E005 flagged missing. |
| No source account, thread, project, canvas, or connector is a runtime dependency | pass | No private links are required. |

- **Overall source-independence result:** pass for the specification.
- **Blocked capability, if any:** the nine binary templates, which this promotion does not produce.

## Provenance and retention

- **Capture boundary:** a short capture record of the Claude thread, held in a private Notion workspace; the thread and its files were not supplied.
- **Completeness:** partial.
- **Source time context:** thread dated 2026-06-14, captured the same day; capture record last edited 2026-06-18; promoted to this repository 2026-12-12.
- **Retention decision:** public-safe. The content is brand design tokens already published in the public stylesheet; no personal, employer or third-party private details were found.
- **Source caveats:** secondary summary; the "zero errors" validation claims come from the thread and were not re-run here because the files are unavailable.

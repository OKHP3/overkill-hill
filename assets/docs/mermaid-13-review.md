# Mermaid 13.0 upgrade review

Reviewed December 26, 2026. Starting point: Mermaid 12.2.0.

## Publisher artifact

- Package: [`@mermaid-js/mermaid-max` 13.0.0](https://registry.npmjs.org/@mermaid-js/mermaid-max/13.0.0), [tarball](https://registry.npmjs.org/@mermaid-js/mermaid-max/-/mermaid-max-13.0.0.tgz).
- SHA-512 matches registry metadata: `sha512-s1h5zfzOcg+fp1qmxPqV7SNedeJ572Fl7HNKjn7kdBXexUYYYKQLbdjMvg+zY8dqdZhqLJzUtJsj13HEKwJbHg==`.
- Vendored: the minified entry, every chunk reachable from it, and THIRD_PARTY_NOTICES, byte for byte. LICENSE comes from the `mermaid` 13.0.0 package.
- npm signature and provenance attestations were not verified.

`mermaid-max` is used because version 13 moved ELK layout and HTML labels out of
core into plugins that need a bundler. This site has no build step.

## What broke, and the fix

| Change in 13 | Effect here | Fix |
|---|---|---|
| The bundle renders every `.mermaid` element itself when imported after page load | Diagrams drawn before theme colors and settings applied, some as error graphics | `mermaid.esm.min.mjs` is now a site entry that turns `startOnLoad` off |
| The output SVG carries class `mermaid` | Finished diagrams hidden by the "not processed yet" rule | Container rules use `:where(:not(svg))` |
| Colors are SVG attributes, not an inline stylesheet | Site node and cluster rules overrode authored colors | Those rules use `:not([fill])`, which leaves version 12 output unchanged |
| `dark` is a new design; the old one is `classic-dark` | Dark diagrams changed palette | Authored `theme` values renamed |
| Node IDs and SVG role changed | Universe map lost its links | Match on `data-id`; set `graphics-document` |
| `themeCSS` removed | Reduced-motion override ignored | Moved to `theme.css` |
| Arrowheads, edge groups and labels use new markup | Browser tests failed | Tests updated |
| Chunks load through `import(helper("chunks/…"))` | Live-edge dependency walk reported BLOCKED, which fails the post-deploy check | `verify-live-edge.py` follows that shape in vendored files only |

The new style selectors also pushed one page 662 bytes over its asset budget.
Decorative comment rules in `theme.css` were shortened; the budget is unchanged.

Reference: [upstream migration guide](https://mermaid.js.org/config/migration.html).

## Visible differences that remain

- `look: neo` is ignored (`LOOK_REMOVED` warning). Authored source is unchanged.
- The vertical heat diagrams lay out narrower and taller. The largest goes from about 2,000 to 4,300 pixels tall at desktop width.
- Line weights, edge label boxes and mindmap and architecture routing differ.

## Validation

Every page that loads Mermaid was captured before and after at 1440 and 390
pixels in dark and light, and selected diagrams were compared by eye. The
repository browser tests, CSP route run, accessibility gate and structural
checks passed locally on Node 22 with Chromium 159 (the repository declares Node
24.13 or newer). Firefox, WebKit and Safari were not tested.

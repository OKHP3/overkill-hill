# Shared foundation release: 2026-12-31

`theme.css`, `app.js` and `mermaid-init.js` are the same files on OverKill Hill, Glee-fully Tools and AskJamie again.
This record names the exact commits that `validate.yml` compares. It replaces
[the 2026-09-09 record](foundation-release-2026-09-09.md) as the current one, and that file stays as history.

**Approval:** the owner approves these versions by merging the pull request that adds this record.

```json
{
  "schema": "okhp3-shared-foundation-release-v1",
  "source": {
    "repository": "overkill-hill",
    "revision": "b0108fe938146285734b7018fee8e1a5190f1f90"
  },
  "site_revisions": {
    "overkill-hill": "b0108fe938146285734b7018fee8e1a5190f1f90",
    "glee-fullytools": "edd0daf7021d6e9059260461f68eae67727005c9",
    "askjamie": "99722f27c4c240ae3c747bef0502acfc8cf50750"
  }
}
```

## Where each version comes from

| Site | Previous pin | New pin | Status on 2026-12-31 |
| --- | --- | --- | --- |
| OverKill Hill | `0ee6bc8` | `b0108fe` | On `main` |
| Glee-fully Tools | `f5689fe` | `edd0daf` | Head of [pull request 170](https://github.com/OKHP3/Glee-fullyTools/pull/170), not merged yet |
| AskJamie | `e800d4a` | `99722f2` | On `main` |

Merge the Glee-fully pull request first. If its head commit changes before the merge, update the pin here and in
`validate.yml`. The brand contract pin (`THEME_CONTROL_CONTRACT_REVISION`) is unchanged.

## File fingerprints

| File | SHA-256 | Bytes |
| --- | --- | ---: |
| `assets/css/theme.css` | `334f036d343ade216996387e94a52f251fa5e9149617f2d6f6fbd9af9fed0dda` | 311667 |
| `assets/js/app.js` | `d056b90b23f6bfb7abaea1096a7096774240c1171b94a9cef49fe57acf94b2e8` | 79981 |
| `assets/js/mermaid-init.js` | `8a7c90f4b454556172629f602a933564483559cdd8d52ccbf1021c0d013327f2` | 17108 |

## Checked

- `scripts/sync-foundation-files.py --verify --release-record` finds the three files identical at these commits.
- `npm run test:theme-controls` passes with the three sites at these commits.

These checks cover the shared files and the color-scheme control. They do not cover every page, other browsers or
screen reader output.

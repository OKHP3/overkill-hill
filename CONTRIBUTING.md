# Contributing

Thanks for your interest in **OverKill Hill P³™**.

This repository primarily contains public website source, writing artifacts, and brand-adjacent materials.

## Helpful contributions
- flagging broken links
- identifying rendering issues
- suggesting documentation clarifications
- proposing cleaner artifact organization for public pages and writings

## Please avoid
- large unsolicited brand rewrites
- structural changes that break live site continuity
- adding placeholder or experimental content to public-facing pages without alignment

## How to contribute
1. Be specific about the file, page, or artifact in question.
2. Describe the problem first, then the proposed improvement.
3. Keep suggestions practical, respectful, and public-artifact focused.

## Validation before you commit
This repo gates every PR, and every release from `main`, through `.github/workflows/validate.yml`. Run these core checks locally first. CI also runs CSP, link, locale, browser, and accessibility checks.

```bash
python3 scripts/validate-site.py            # editorial + structural site validator
python3 scripts/build-site.py --check       # generated HTML matches site-src/
python3 scripts/build-search-index.py --check # search-index freshness + orphan detector
```

If you change content, run `python3 scripts/build-search-index.py` (without `--check`) to rebuild the search index. English pages are generated from `site-src/`, so edit the source there and run `python3 scripts/build-site.py` to rebuild the HTML. See `README.md` → "Build / maintenance scripts" for the full list.

## Changelog
Don't edit `CHANGELOG.md` directly. Add a short note in `docs/changes/`; its `README.md` shows the format.

## Maintainer
Jamie Hill / OverKill Hill P³™  
contact@overkillhill.com

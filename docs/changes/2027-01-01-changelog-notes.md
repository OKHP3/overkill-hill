## 2027-01-01: Changelog entries in their own files

- Write each changelog entry as a small file in `docs/changes/`, so open pull requests stop clashing in `CHANGELOG.md`.
- Add `scripts/fold-changelog.py`, which checks the notes in CI and moves them into `CHANGELOG.md`. No page changed.

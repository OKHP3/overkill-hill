# Changelog notes

Every pull request used to add its entry at the top of `CHANGELOG.md`, so two open pull requests nearly always
clashed there. Now each one adds its own small file here instead.

## Add a note

Create `docs/changes/YYYY-MM-DD-short-name.md`. Use a name no other open pull request would pick. Write the entry as
it should read in the changelog:

```text
## 2027-01-01: What changed, in a few words

- One or more bullets for a reader of the site or the repository.
```

Check it with `python3 scripts/fold-changelog.py`. CI runs the same check.

## Move the notes into the changelog

Do this in a pull request of its own, when enough notes have piled up:

```bash
python3 scripts/fold-changelog.py --write
```

It puts each entry into `CHANGELOG.md` by date, newest first, and deletes the notes it moved.

An open pull request that already edits `CHANGELOG.md` can stay as it is.

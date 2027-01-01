#!/usr/bin/env python3
"""Check the changelog notes in docs/changes/, or move them into CHANGELOG.md.

python3 scripts/fold-changelog.py          check every note, change nothing
python3 scripts/fold-changelog.py --write  move the notes into CHANGELOG.md and delete them
"""
from __future__ import annotations

import argparse
import datetime
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = re.compile(r"(\d{4}-\d{2}-\d{2})-[a-z0-9]+(?:-[a-z0-9]+)*\.md")
HEADING = re.compile(r"## (\d{4}-\d{2}-\d{2}): \S.*")


def read_notes(folder: Path) -> tuple[list[tuple[str, Path, str]], list[str]]:
    """Return (date, path, text) for each note, newest first, and the problems found."""
    notes, problems = [], []
    for path in sorted(folder.iterdir()) if folder.is_dir() else []:
        if path.name == "README.md":
            continue
        name = NAME.fullmatch(path.name)
        if not name or not path.is_file():
            problems.append(f"{path.name}: name it YYYY-MM-DD-short-name.md")
            continue
        text = path.read_text(encoding="utf-8").strip()
        first, _, body = text.partition("\n")
        heading = HEADING.fullmatch(first.rstrip())
        try:
            datetime.date.fromisoformat(name[1])
        except ValueError:
            problems.append(f"{path.name}: {name[1]} is not a date")
            continue
        if not heading or heading[1] != name[1]:
            problems.append(f"{path.name}: start with '## {name[1]}: What changed'")
        elif not re.search(r"^- \S", body, re.M):
            problems.append(f"{path.name}: add at least one bullet under the heading")
        elif re.search(r"^#{1,2} ", body, re.M):
            problems.append(f"{path.name}: one entry for each file")
        else:
            notes.append((name[1], path, text))
    return sorted(notes, key=lambda note: note[0], reverse=True), problems


def fold(changelog: str, notes: list[tuple[str, Path, str]]) -> str:
    """Put each note above the first entry that is not newer than it."""
    # Bottom up, so that notes with the same date keep their order.
    for date, _, text in reversed(notes):
        entries = list(re.finditer(r"^## .*$", changelog, re.M))
        place = len(changelog)
        for entry in entries:
            dated = HEADING.fullmatch(entry[0].rstrip())
            if not dated or dated[1] <= date:
                place = entry.start()
                break
        before = changelog[:place].rstrip("\n")
        after = changelog[place:]
        changelog = f"{before}\n\n{text}\n" + (f"\n{after}" if after else "")
    return changelog


def main(argv: list[str] | None = None, root: Path = ROOT) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--write", action="store_true", help="move the notes into CHANGELOG.md")
    args = parser.parse_args(argv)
    notes, problems = read_notes(root / "docs/changes")
    if problems:
        print("\n".join(f"docs/changes/{problem}" for problem in problems), file=sys.stderr)
        return 1
    if args.write and notes:
        changelog = root / "CHANGELOG.md"
        text = fold(changelog.read_bytes().decode("utf-8"), notes)
        changelog.write_bytes(text.encode("utf-8"))
        for _, path, _ in notes:
            path.unlink()
    print(f"{len(notes)} changelog note(s) {'moved into CHANGELOG.md' if args.write else 'ready'}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

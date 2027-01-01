#!/usr/bin/env python3
"""Changelog notes are checked, and fold into CHANGELOG.md without losing an entry."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import re
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("fold_changelog", ROOT / "scripts/fold-changelog.py")
fold_changelog = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(fold_changelog)

OLD = "# Changelog\n\nIntro.\n\n## 2027-01-03: C\n\n- c\n\n## 2027-01-01: A\n\n- a\n\n## [Unreleased]\n\n- u\n"


class FoldChangelogTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.notes = self.root / "docs/changes"
        self.notes.mkdir(parents=True)
        (self.notes / "README.md").write_text("# Notes\n", encoding="utf-8")
        (self.root / "CHANGELOG.md").write_text(OLD, encoding="utf-8")

    def note(self, name: str, text: str) -> None:
        (self.notes / name).write_text(text, encoding="utf-8")

    def run_script(self, *args: str) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = fold_changelog.main(list(args), self.root)
        return code, output.getvalue()

    def changelog(self) -> str:
        return (self.root / "CHANGELOG.md").read_text(encoding="utf-8")

    def test_notes_land_by_date_and_are_deleted(self) -> None:
        self.note("2027-01-04-d.md", "## 2027-01-04: D\n\n- d\n")
        self.note("2027-01-02-x.md", "## 2027-01-02: X\n\n- x\n")
        self.note("2027-01-02-y.md", "## 2027-01-02: Y\n\n- y\n")
        self.note("2026-12-01-z.md", "## 2026-12-01: Z\n\n- z\n")
        self.assertEqual(self.run_script("--write")[0], 0)
        text = self.changelog()
        self.assertEqual(re.findall(r"^- (\w)$", text, re.M), list("dcxyazu"))
        self.assertNotIn("\n\n\n", text)
        for block in OLD.strip().split("\n\n"):
            self.assertIn(block, text)
        self.assertEqual([p.name for p in self.notes.iterdir()], ["README.md"])

    def test_check_changes_nothing(self) -> None:
        self.note("2027-01-04-d.md", "## 2027-01-04: D\n\n- d\n")
        self.assertEqual(self.run_script()[0], 0)
        self.assertEqual(self.changelog(), OLD)
        self.assertTrue((self.notes / "2027-01-04-d.md").exists())

    def test_a_bad_note_stops_the_move(self) -> None:
        self.note("2027-01-04-good.md", "## 2027-01-04: D\n\n- d\n")
        for name, text in {
            "Notes.md": "## 2027-01-04: D\n\n- d\n",
            "2027-02-30-day.md": "## 2027-02-30: D\n\n- d\n",
            "2027-01-04-other-date.md": "## 2027-01-05: D\n\n- d\n",
            "2027-01-04-empty.md": "## 2027-01-04: D\n",
            "2027-01-04-two.md": "## 2027-01-04: D\n\n- d\n\n## 2027-01-04: E\n\n- e\n",
        }.items():
            with self.subTest(name):
                self.note(name, text)
                code, output = self.run_script("--write")
                self.assertEqual(code, 1)
                self.assertIn(name, output)
                self.assertEqual(self.changelog(), OLD)
                (self.notes / name).unlink()

    def test_the_notes_in_this_repository_are_valid(self) -> None:
        self.assertEqual(fold_changelog.read_notes(ROOT / "docs/changes")[1], [])


if __name__ == "__main__":
    unittest.main()

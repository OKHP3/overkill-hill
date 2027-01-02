#!/usr/bin/env python3
"""The Markdown manifesto must be current and carry everything the page says."""
import html
import re
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PAGE = ROOT / "site-src/pages/manifesto/index.main.html"
COPY = ROOT / "assets/downloads/overkill-hill-manifesto.md"
SCRIPT = ROOT / "scripts/build-manifesto-markdown.py"


def words(text: str) -> str:
    return " ".join(re.findall(r"[^\W_]+", html.unescape(re.sub(r"<[^>]+>", " ", text))))


class ManifestoMarkdownTests(unittest.TestCase):
    def setUp(self) -> None:
        self.copy = COPY.read_text(encoding="utf-8")
        page = PAGE.read_text(encoding="utf-8")
        self.page = page[:page.index('<aside aria-label="Table of contents"')]

    def test_copy_is_current(self) -> None:
        run = subprocess.run([sys.executable, str(SCRIPT), "--check"],
                             capture_output=True, text=True, check=False)
        self.assertEqual(run.returncode, 0, run.stdout + run.stderr)

    def test_same_words_in_the_same_order(self) -> None:
        page = self.page
        for furniture in (
            r'<p class="hero-eyebrow">.*?</p>', r"<h1\b.*?</h1>",
            r'<div class="hero-actions">.*?</div>', r'<a class="section-anchor-badge".*?</a>',
            r'<span class="callout-icon">.*?</span>', r'<a class="btn .*?</a>',
            r"<p data-page-only.*?</p>", r"<!--.*?-->",
        ):
            page, count = re.subn(furniture, " ", page, flags=re.S)
            self.assertTrue(count, furniture)
        page = re.sub(r">Principle 0?(\d+)<", r"> \1 <", page)
        page = re.sub(r'<img\b[^>]*\balt="([^"]*)"[^>]*>', r" Image \1 ", page)
        body = self.copy.split("the page is right.\n", 1)[1]
        plain = re.sub(r"\]\([^)]*\)", "]", body).replace("```text", "")
        self.assertEqual(words(plain).split(), words(page).split())

    def test_structure_survives(self) -> None:
        self.assertEqual(self.copy.count("\n```text\n"), self.page.count("<pre "))
        self.assertEqual(len(re.findall(r"^## ", self.copy, re.M)), self.page.count("<h2"))
        self.assertEqual(len(re.findall(r"^### ", self.copy, re.M)), self.page.count("<h3"))
        quotes = re.findall(r"(?:^>.*\n)+", self.copy, re.M)
        self.assertEqual(len(quotes), self.page.count('class="pull-quote-okh"'))

    def test_notes_that_stay_on_the_page_only_point_at_downloads(self) -> None:
        notes = re.findall(r"<p data-page-only.*?</p>", self.page, re.S)
        self.assertEqual(len(notes), 2)
        for note in notes:
            self.assertIn('href="/assets/downloads/', note)

    def test_twelve_numbered_principles(self) -> None:
        numbers = re.findall(r"^### (\d+)\. ", self.copy, re.M)
        self.assertEqual(numbers, [str(n) for n in range(1, 13)])

    def test_links_work_outside_the_site(self) -> None:
        targets = re.findall(r"\]\(([^)]*)\)", self.copy)
        self.assertTrue(targets)
        for target in targets:
            self.assertTrue(target.startswith("https://"), target)


if __name__ == "__main__":
    unittest.main()

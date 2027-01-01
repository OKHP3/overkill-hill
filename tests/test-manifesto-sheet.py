#!/usr/bin/env python3
"""Keep the one-page manifesto sheet word for word with the published page."""
import html
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHEET = ROOT / "assets/docs/manifesto-theatrical-cut.md"
PAGE = ROOT / "site-src/pages/manifesto/index.main.html"
PDF = ROOT / "assets/downloads/overkill-hill-manifesto-one-page.pdf"


def words(markup: str) -> str:
    text = html.unescape(re.sub(r"<[^>]+>", " ", markup))
    return re.sub(r"\s+", " ", text).strip()


class ManifestoSheetTests(unittest.TestCase):
    def setUp(self) -> None:
        self.sheet = SHEET.read_text(encoding="utf-8")
        self.markup = PAGE.read_text(encoding="utf-8")

    def test_every_quoted_line_is_on_the_page(self) -> None:
        page = words(self.markup)
        quotes = re.findall(r"^> (.+)$", self.sheet, re.M)
        self.assertEqual(len(quotes), 14)
        for quote in quotes:
            with self.subTest(quote=quote):
                self.assertIn(quote, page)

    def test_principles_match_in_order(self) -> None:
        living = self.markup[self.markup.index('id="not-minimalism"'):]
        published = [words(m) for m in re.findall(r"<h3[^>]*>(.*?)</h3>", living, re.S)]
        self.assertEqual(re.findall(r"^### (.+)$", self.sheet, re.M), published)

    def test_page_links_to_the_sheet(self) -> None:
        self.assertTrue(PDF.is_file())
        self.assertIn(f'href="/{PDF.relative_to(ROOT).as_posix()}"', self.markup)


if __name__ == "__main__":
    unittest.main()

#!/usr/bin/env python3
"""Keep the one-page manifesto sheet word for word with the published page."""
import hashlib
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

    def test_opening_and_closing_are_on_the_page(self) -> None:
        page = words(self.markup)
        for name in ("Opening", "Closing"):
            quotes = re.findall(rf"^## {name}\n\n> (.+)$", self.sheet, re.M)
            self.assertEqual(len(quotes), 1, name)
            self.assertIn(quotes[0], page)

    def test_each_principle_quotes_its_own_section(self) -> None:
        living = self.markup[self.markup.index('id="not-minimalism"'):]
        parts = re.split(r"<h3[^>]*>(.*?)</h3>", living, flags=re.S)[1:]
        titles, bodies = [words(t) for t in parts[::2]], [words(b) for b in parts[1::2]]
        quoted = re.findall(r"^### (.+)\n\n> (.+)$", self.sheet, re.M)
        self.assertEqual(len(quoted), 12)
        self.assertEqual([title for title, _ in quoted], titles)
        for (title, quote), body in zip(quoted, bodies):
            with self.subTest(title=title):
                self.assertIn(quote, body)

    def test_pdf_was_built_from_this_wording(self) -> None:
        stamp = hashlib.sha256(self.sheet.encode("utf-8")).hexdigest()
        pdf = PDF.read_bytes()
        self.assertTrue(pdf.rstrip().endswith(b"%%EOF"))
        self.assertIn(
            f"\n% source-sha256: {stamp}\nstartxref".encode(), pdf,
            "Rebuild the PDF: node scripts/build-manifesto-sheet.mjs",
        )

    def test_page_links_to_the_sheet(self) -> None:
        self.assertTrue(PDF.is_file())
        self.assertIn(f'href="/{PDF.relative_to(ROOT).as_posix()}"', self.markup)


if __name__ == "__main__":
    unittest.main()

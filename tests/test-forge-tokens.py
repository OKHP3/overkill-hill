"""Check the shared token block that the companion apps copy out of theme.css."""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CSS = (ROOT / "assets/css/theme.css").read_text(encoding="utf-8")
START = "/* @forge-tokens:start */"
END = "/* @forge-tokens:end */"
SELECTORS = {":root", ".dark", "@theme inline"}


def without_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def tokens(css, selector=":root"):
    found = {}
    for body in re.findall(re.escape(selector) + r"\s*\{([^{}]*)\}", without_comments(css)):
        for name, value in re.findall(r"(--[\w-]+)\s*:\s*([^;]+);", body):
            found[name] = " ".join(value.split())
    return found


class ForgeTokenBlock(unittest.TestCase):
    def setUp(self):
        self.assertEqual(CSS.count(START), 1, "theme.css needs exactly one start marker")
        self.assertEqual(CSS.count(END), 1, "theme.css needs exactly one end marker")
        self.assertLess(CSS.index(START), CSS.index(END))
        self.block = CSS[CSS.index(START) + len(START):CSS.index(END)]

    def test_the_end_line_of_the_file_is_last(self):
        self.assertTrue(CSS.endswith("\n/* @shared-theme:end */\n"))

    def test_block_holds_tokens_only(self):
        code = without_comments(self.block)
        rules = re.findall(r"([^{}]+)\{([^{}]*)\}", code)
        self.assertEqual({selector.strip() for selector, _ in rules}, SELECTORS)
        self.assertEqual(re.sub(r"[^{}]+\{[^{}]*\}", "", code).strip(), "")
        for _, body in rules:
            for line in filter(None, (part.strip() for part in body.split(";"))):
                self.assertTrue(line.startswith("--"), f"not a custom property: {line}")

    def test_site_tokens_come_first(self):
        # assets/scripts/check-contrast.py reads the first :root rule as the site's own.
        before = without_comments(CSS[:CSS.index(START)])
        self.assertIn(":root", before)
        self.assertIn("--color-bg", tokens(before))

    def test_shared_names_have_the_site_value(self):
        site = tokens(CSS[:CSS.index(START)])
        for name, value in tokens(self.block).items():
            self.assertEqual(site.get(name, value), value, name)

    def test_brand_colors_match_the_site(self):
        shared = tokens(self.block)
        for name, value in {
            "--okh-forge-bg": "#f0ebe5",
            "--okh-forge-rust": "#c46a2c",
            "--okh-forge-amber": "#e6a03c",
            "--okh-forge-teal": "#1c3a34",
        }.items():
            self.assertEqual(shared.get(name), value, name)

    def test_both_palettes_are_complete(self):
        palette = {
            "--background", "--foreground", "--border", "--card", "--card-foreground", "--popover",
            "--primary", "--primary-foreground", "--secondary", "--muted", "--muted-foreground",
            "--accent", "--accent-foreground", "--destructive", "--input", "--ring",
        }
        for selector in (":root", ".dark"):
            self.assertEqual(palette - tokens(self.block, selector).keys(), set(), selector)

    def test_block_has_no_em_dash(self):
        self.assertNotIn("\u2014", self.block)


if __name__ == "__main__":
    unittest.main()

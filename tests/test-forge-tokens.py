"""Check the shared token block that the companion apps copy out of theme.css."""

import colorsys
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


def contrast(first, second):
    """Return the WCAG contrast ratio of two "hue saturation% lightness%" tokens."""
    def luminance(token):
        hue, saturation, lightness = (float(part.rstrip("%")) for part in token.split())
        channels = colorsys.hls_to_rgb(hue / 360, lightness / 100, saturation / 100)
        linear = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
        return 0.2126 * linear[0] + 0.7152 * linear[1] + 0.0722 * linear[2]

    low, high = sorted((luminance(first), luminance(second)))
    return (high + 0.05) / (low + 0.05)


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

    def test_text_is_readable_on_its_own_color(self):
        # White on this red is 4.05:1. No single red carries white text and also reads as
        # text on the dark page, so an app needs another style for a filled delete button.
        known = {(".dark", "--destructive-foreground")}
        for selector in (":root", ".dark"):
            palette = {**tokens(self.block), **tokens(self.block, selector)}
            for name, value in palette.items():
                surface = palette.get(name.removesuffix("-foreground"))
                if not name.endswith("-foreground") or surface is None:
                    continue
                ratio = contrast(value, surface)
                if (selector, name) in known:
                    self.assertLess(ratio, 4.5, f"{selector} {name} passes now, so drop it from known")
                else:
                    self.assertGreaterEqual(ratio, 4.5, f"{selector} {name}")

    def test_rust_text_is_readable_on_every_surface(self):
        for selector in (":root", ".dark"):
            palette = {**tokens(self.block), **tokens(self.block, selector)}
            for surface in ("--background", "--card", "--popover", "--muted"):
                for text in ("--foreground", "--muted-foreground", "--accent-foreground"):
                    ratio = contrast(palette[text], palette[surface])
                    self.assertGreaterEqual(ratio, 4.5, f"{selector} {text} on {surface}")

    def test_block_has_no_em_dash(self):
        self.assertNotIn("\u2014", self.block)


if __name__ == "__main__":
    unittest.main()

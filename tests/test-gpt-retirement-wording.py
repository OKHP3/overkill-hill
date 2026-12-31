#!/usr/bin/env python3
"""Keep retired-GPT wording from returning to the public pages.

OpenAI retired Custom GPTs on December 11, 2026 for most accounts and
workspaces. Published pages must not link to ChatGPT GPT pages, describe the
retirement as something still to come, or offer to build a Custom GPT.
Archived scripts and dated audit records are not published pages and are not
checked.
"""
from __future__ import annotations

import re
import unittest
from html import unescape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {"assets", "docs", "i18n", "node_modules", "scripts", "site-src", "tests", "dist"}
GPT_LINK = re.compile(r"(?:chatgpt|chat\.openai)\.com/(?:g/|gpts\b)", re.I)


def compiled(*patterns: str) -> list[re.Pattern[str]]:
    return [re.compile(pattern, re.I) for pattern in patterns]


FUTURE_RETIREMENT = compiled(
    r"(?:has|have) scheduled the retirement of Custom GPTs",
    r"OpenAI (?:will retire|is retiring|has announced the retirement of) Custom GPTs",
    r"Custom GPTs are (?:scheduled|going|about|due) to (?:retire|be retired)",
    r"Custom GPTs will (?:retire|be retired)",
    r"Custom GPTs retire on",
    r"scheduled retirement date for Custom GPTs",
    r"The era of Custom GPTs is ending",
    r"Einstellung der Custom GPTs für den",
    r"ha programado la retirada de los Custom GPTs",
    r"a (?:programmé|annoncé) (?:l’arrêt|le retrait|la fin) des Custom GPTs",
)
GPT_OFFER = compiled(
    r"custom GPT (?:systems|architecture)",
    r"launch a working custom GPT",
    r"production-grade Custom GPTs?",
    r"Need a Custom GPT",
    r"Planned GPTs",
)


def public_text(source: str) -> str:
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", " ", source)))


def problems(source: str) -> list[str]:
    found = ["link to a ChatGPT GPT page"] if GPT_LINK.search(source) else []
    # Search the raw source too, because titles and descriptions live in attributes.
    text = public_text(source) + " " + re.sub(r"\s+", " ", unescape(source))
    found += [f"future-tense retirement: {p.pattern}" for p in FUTURE_RETIREMENT if p.search(text)]
    found += [f"offers a custom GPT: {p.pattern}" for p in GPT_OFFER if p.search(text)]
    return found


def published_files() -> list[Path]:
    pages = []
    for path in ROOT.rglob("*.html"):
        parts = path.relative_to(ROOT).parts
        if not SKIP_DIRS.intersection(parts) and not any(part.startswith(".") for part in parts):
            pages.append(path)
    return sorted(pages) + [ROOT / "llms.txt", ROOT / "site.webmanifest"]


class GptRetirementWordingTest(unittest.TestCase):
    def test_detector_catches_known_bad_copy(self) -> None:
        for bad in (
            '<a href="https://chatgpt.com/g/g-123-example">Open</a>',
            "<p>OpenAI has scheduled the\n retirement of <em>Custom GPTs</em> for December 11.</p>",
            '<meta content="Custom GPTs are scheduled to retire December 11, 2026." name="description"/>',
            "<p>OpenAI is retiring Custom GPTs.</p>",
            "<p>The era of Custom GPTs is ending.</p>",
            "<p>OpenAI hat die Einstellung der Custom GPTs für den 11. Dezember angekündigt.</p>",
            "<p>OpenAI ha programado la retirada de los Custom GPTs para diciembre.</p>",
            "<p>Need a Custom GPT that works?</p>",
        ):
            self.assertTrue(problems(bad), bad)

    def test_detector_allows_settled_history(self) -> None:
        for good in (
            "<p>OpenAI retired Custom GPTs on December 11, 2026.</p>",
            "<p>OpenAI had scheduled the retirement of Custom GPTs, and it happened.</p>",
            "<p>It began as custom GPTs.</p>",
        ):
            self.assertEqual(problems(good), [], good)

    def test_published_pages_use_settled_wording(self) -> None:
        files = published_files()
        self.assertGreater(len(files), 40)
        failures = [
            f"{path.relative_to(ROOT)}: {problem}"
            for path in files
            for problem in problems(path.read_text(encoding="utf-8"))
        ]
        self.assertEqual(failures, [])


if __name__ == "__main__":
    unittest.main()

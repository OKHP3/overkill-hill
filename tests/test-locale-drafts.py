#!/usr/bin/env python3
"""Protect the regional locale draft generator from cross-locale drift."""
from __future__ import annotations

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BUILDER = ROOT / "scripts" / "build-locale-drafts.py"
SPEC = importlib.util.spec_from_file_location("build_locale_drafts", BUILDER)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError(f"Could not load locale builder: {BUILDER}")
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class LocaleDraftBuilderTests(unittest.TestCase):
    def test_regional_footer_preserves_visible_address_and_wrap_point(self):
        for route, rel in MODULE.ROUTES.items():
            canonical = (ROOT / rel).read_text(encoding="utf-8")
            reviewed = ROOT / "i18n/pilot/es-mx/reviewed" / MODULE.REVIEWED_ES_MX[rel]
            for locale in ("en-gb", "es-mx"):
                with self.subTest(locale=locale, route=route):
                    dictionary, _ = MODULE.load_pair_contract(locale)
                    page = (MODULE.build_en_gb(canonical, route, dictionary) if locale == "en-gb"
                            else MODULE.build_es_mx(reviewed.read_text(encoding="utf-8"), canonical, route, dictionary))
                    for html in (page, (ROOT / locale / rel).read_text(encoding="utf-8")):
                        footer = MODULE.BeautifulSoup(html, "html.parser").select_one("footer.site-footer")
                        mail = footer.select_one('a[href="mailto:contact@overkillhill.com"]')
                        self.assertEqual(mail.get_text(), "contact@overkillhill.com")
                        self.assertEqual([str(n) for n in mail.contents], ["contact@", "<wbr/>", "overkillhill.com"])
                        if locale == "en-gb":
                            self.assertIsNotNone(footer.select_one("h3 wbr"))

    def test_homepage_feature_survives_regional_regeneration(self):
        canonical = (ROOT / "index.html").read_text(encoding="utf-8")
        reviewed = (ROOT / "i18n/pilot/es-mx/reviewed/index.html").read_text(encoding="utf-8")

        def feature_units(page):
            cards = MODULE.BeautifulSoup(page, "html.parser").select("article.latest-card")
            self.assertEqual(len(cards), 1)
            card = cards[0]
            return {
                "text": " ".join(card.get_text(" ", strip=True).split()),
                "links": [link.get("href") for link in card.select("a")],
                "images": [dict(image.attrs) for image in card.select("img, source")],
            }

        for locale in ("en-gb", "es-mx"):
            with self.subTest(locale=locale):
                dictionary, _profile = MODULE.load_pair_contract(locale)
                rendered = (
                    MODULE.build_en_gb(canonical, "/", dictionary)
                    if locale == "en-gb"
                    else MODULE.build_es_mx(reviewed, canonical, "/", dictionary)
                )
                current = (ROOT / locale / "index.html").read_text(encoding="utf-8")
                self.assertEqual(feature_units(rendered), feature_units(current))
                self.assertNotIn('id="capability-transition-dialog"', rendered)
                self.assertIn('class="capability-transition-notice container"', rendered)

    def test_es_mx_uses_reviewed_input_and_keeps_the_reviewed_file_untouched(self):
        canonical = (ROOT / "index.html").read_text(encoding="utf-8")
        reviewed_path = ROOT / "i18n" / "pilot" / "es-mx" / "reviewed" / "index.html"
        reviewed_before = reviewed_path.read_text(encoding="utf-8")
        dictionary, _profile = MODULE.load_pair_contract("es-mx")

        rendered = MODULE.build_es_mx(reviewed_before, canonical, "/", dictionary)

        self.assertEqual(reviewed_before, reviewed_path.read_text(encoding="utf-8"))
        self.assertIn('<html lang="es-MX">', rendered)
        self.assertIn('content="noindex, follow"', rendered)
        self.assertIn('href="/writings/murderbird/" hreflang="en"', rendered)
        self.assertIn('aria-label="Language: Español (México) · Borrador"', rendered)
        self.assertIn('src="/assets/img/', rendered)
        self.assertIn('.png"', rendered)
        self.assertIn('loading="lazy"', rendered)
        self.assertIn('property="og:locale" content="es_MX"', rendered)
        self.assertIn('class="site-specials site-specials--okh"', rendered)
        production_es_mx = (ROOT / "es-mx" / "index.html").read_text(encoding="utf-8")
        self.assertIn('data-banner-release="v1.0"', production_es_mx)
        self.assertIn('data-banner-release="v1.0"', rendered)

    def test_en_gb_preserves_murderbird_copy_boundaries(self):
        canonical = (ROOT / "index.html").read_text(encoding="utf-8")
        dictionary, _profile = MODULE.load_pair_contract("en-gb")

        rendered = MODULE.build_en_gb(canonical, "/", dictionary)

        self.assertIn('<html lang="en-GB">', rendered)
        self.assertIn('content="noindex, follow"', rendered)
        self.assertIn('src="/assets/img/', rendered)
        self.assertIn('.png"', rendered)
        self.assertIn('loading="lazy"', rendered)
        self.assertIn('The MurderBird stands on two metal feet', rendered)
        self.assertNotIn('sentinel', rendered.lower())
        self.assertIn('href="/writings/murderbird/" hreflang="en"', rendered)
        self.assertIn('og:locale', rendered)
        self.assertIn('en_GB', rendered)

    def test_visible_text_adapter_leaves_brand_tokens_and_paths_alone(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            sample = root / "sample.html"
            sample.write_text(
                '<p>colors /about/ MurderBird and https://overkillhill.com/writings/murderbird/</p>',
                encoding="utf-8",
            )
            dictionary = {
                "entries": [
                    {"source": "colors", "target": "colours", "handling": "adapt"},
                    {"source": "MurderBird", "target": "Never", "handling": "preserve"},
                    {"source": "/about/", "target": "/x/", "handling": "preserve"},
                ]
            }
            rendered = MODULE.adapt_visible_text(sample.read_text(encoding="utf-8"), dictionary)

            self.assertIn("colours", rendered)
            self.assertIn("MurderBird", rendered)
            self.assertIn("/about/", rendered)
            self.assertIn("https://overkillhill.com/writings/murderbird/", rendered)
            self.assertNotIn("Never", rendered)

    def test_canonical_hash_ignores_generated_metadata_but_not_visible_text(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "source.html"
            generated = root / "generated.html"
            changed = root / "changed.html"
            source.write_text(
                '<meta http-equiv="Content-Security-Policy" content="one"><link href="/assets/css/theme.css?v=11111111"><p>stable</p>',
                encoding="utf-8",
            )
            generated.write_text(
                '<meta content="two" http-equiv="Content-Security-Policy"><link href="/assets/css/theme.css?v=22222222"><p>stable</p>',
                encoding="utf-8",
            )
            changed.write_text(
                '<meta http-equiv="Content-Security-Policy" content="two"><link href="/assets/css/theme.css?v=22222222"><p>changed</p>',
                encoding="utf-8",
            )

            self.assertEqual(MODULE.canonical_text_hash(source), MODULE.canonical_text_hash(generated))
            self.assertNotEqual(MODULE.canonical_text_hash(source), MODULE.canonical_text_hash(changed))

    def test_source_updates_are_bound_to_the_retained_baseline(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            base = root / MODULE._provenance.BASE_RECORD
            update = root / MODULE._provenance.HOMEPAGE_UPDATE
            base.parent.mkdir(parents=True, exist_ok=True)
            base.write_text(json.dumps({"current_release_shell": {
                "release": "v1.0", "normalized_routes": {"/": "a" * 64, "/about/": "b" * 64}
            }}), encoding="utf-8")
            payload = {"base_record": MODULE._provenance.BASE_RECORD, "route": "/",
                       "previous_normalized_sha256": "a" * 64, "normalized_sha256": "c" * 64}
            update.write_text(json.dumps(payload), encoding="utf-8")
            navigation = root / MODULE._provenance.NAVIGATION_UPDATE
            revised_routes = {"/": "d" * 64, "/about/": "e" * 64}
            nav_record = {"previous_record": MODULE._provenance.HOMEPAGE_UPDATE,
                          "previous_normalized_routes": {"/": "c" * 64, "/about/": "b" * 64},
                          "normalized_routes": revised_routes}
            navigation.write_text(json.dumps(nav_record), encoding="utf-8")
            footer = root / MODULE._provenance.FOOTER_UPDATE
            final_routes = {"/": "f" * 64, "/about/": "1" * 64}
            footer_record = {"previous_record": MODULE._provenance.NAVIGATION_UPDATE,
                             "previous_normalized_routes": revised_routes, "normalized_routes": final_routes}
            footer.write_text(json.dumps(footer_record), encoding="utf-8")
            status = root / MODULE._provenance.PROJECT_STATUS_UPDATE
            status_routes = {"/": "f" * 64, "/about/": "2" * 64}
            status_record = {"previous_record": MODULE._provenance.FOOTER_UPDATE,
                             "previous_normalized_routes": final_routes, "normalized_routes": status_routes}
            status.write_text(json.dumps(status_record), encoding="utf-8")
            shell = MODULE._provenance.load_release_shell(root)
            self.assertEqual(shell["normalized_routes"], status_routes)
            for invalid in ({"previous_record": MODULE._provenance.NAVIGATION_UPDATE},
                            {"previous_normalized_routes": revised_routes},
                            {"normalized_routes": {"/": "f" * 64}}):
                with self.subTest(invalid_status=invalid):
                    status.write_text(json.dumps(status_record | invalid), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "invalid regional project status source provenance"):
                        MODULE._provenance.load_release_shell(root)
            status.write_text(json.dumps(status_record), encoding="utf-8")
            for invalid in ({"previous_record": MODULE._provenance.HOMEPAGE_UPDATE},
                            {"previous_normalized_routes": final_routes},
                            {"normalized_routes": {"/": "f" * 64}},
                            {"normalized_routes": {"/": "invalid", "/about/": "1" * 64}}):
                with self.subTest(invalid_footer=invalid):
                    footer.write_text(json.dumps(footer_record | invalid), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "invalid regional footer source provenance"):
                        MODULE._provenance.load_release_shell(root)
            footer.write_text(json.dumps(footer_record), encoding="utf-8")
            for invalid in ({"previous_normalized_routes": {"/": "c" * 64, "/about/": "a" * 64}},
                            {"normalized_routes": {"/": "d" * 64}},
                            {"normalized_routes": {"/": "invalid", "/about/": "e" * 64}}):
                with self.subTest(invalid=invalid):
                    navigation.write_text(json.dumps(nav_record | invalid), encoding="utf-8")
                    with self.assertRaisesRegex(ValueError, "invalid regional navigation source provenance"):
                        MODULE._provenance.load_release_shell(root)
            navigation.write_text(json.dumps(nav_record), encoding="utf-8")
            payload["previous_normalized_sha256"] = "d" * 64
            update.write_text(json.dumps(payload), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "invalid regional homepage source provenance"):
                MODULE._provenance.load_release_shell(root)


if __name__ == "__main__":
    unittest.main()

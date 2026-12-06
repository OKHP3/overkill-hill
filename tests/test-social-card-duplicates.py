import importlib.util
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from functools import partial
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate-site.py"
SPEC = importlib.util.spec_from_file_location("validate_site", SCRIPT)
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

LOCALE_SCRIPT = ROOT / "scripts" / "check-locale-links.py"
LOCALE_SPEC = importlib.util.spec_from_file_location("check_locale_links", LOCALE_SCRIPT)
LOCALE_MODULE = importlib.util.module_from_spec(LOCALE_SPEC)
assert LOCALE_SPEC.loader is not None
LOCALE_SPEC.loader.exec_module(LOCALE_MODULE)

SOCIAL_IMAGE = "https://overkillhill.com/assets/img/etch-ai-sketch-using-a-council-to-design-at-velocity.png"
CONFLICTING_SOCIAL_IMAGE = "https://example.test/conflicting-card.png"
ENCODED_SOCIAL_IMAGE_URL = f"{SOCIAL_IMAGE}?width=1200&amp;height=630"
NUMERIC_ENCODED_SOCIAL_IMAGE_URL = f"{SOCIAL_IMAGE}?width=1200&#38;height=630"
DIFFERENT_ENCODED_SOCIAL_IMAGE_URL = f"{SOCIAL_IMAGE}?width=1200&#38;height=631"
THREE_SOCIAL_IMAGE_VALUES = (
    SOCIAL_IMAGE,
    "https://example.test/second-card.png",
    "https://example.test/third-card.png",
)
REPEATED_CONFLICT_VALUES = (
    SOCIAL_IMAGE,
    SOCIAL_IMAGE,
    CONFLICTING_SOCIAL_IMAGE,
)
SOCIAL_CARD_DUPLICATE_KEYS = (
    "og:image",
    "og:image:alt",
    "og:image:width",
    "og:image:height",
    "og:image:type",
    "twitter:image",
    "twitter:image:alt",
)
CONFLICTING_SOCIAL_VALUES = {
    "og:image": CONFLICTING_SOCIAL_IMAGE,
    "og:image:alt": "Conflicting fixture social preview",
    "og:image:width": "1200",
    "og:image:height": "630",
    "og:image:type": "image/jpeg",
    "twitter:image": CONFLICTING_SOCIAL_IMAGE,
    "twitter:image:alt": "Conflicting fixture social preview",
}
SOCIAL_CARD_VALUES = {
    "og:image": SOCIAL_IMAGE,
    "og:image:alt": "Fixture social preview",
    "og:image:width": "1536",
    "og:image:height": "1024",
    "og:image:type": "image/png",
    "twitter:image": SOCIAL_IMAGE,
    "twitter:image:alt": "Fixture social preview",
}
MIXED_CONFLICTING_KEYS = (
    "og:image:alt",
    "og:image:width",
    "twitter:image",
)


def social_card_tags(*, duplicate: str | None = None) -> str:
    uses_encoded_image_url = duplicate in {
        "equivalent-url-entities",
        "different-url-entities",
    }
    image_url = ENCODED_SOCIAL_IMAGE_URL if uses_encoded_image_url else SOCIAL_IMAGE
    fields = [
        ("og:image", f'<meta property="og:image" content="{image_url}">'),
        (
            "og:image:alt",
            '<meta property="og:image:alt" content="Fixture &amp; social preview">'
            if duplicate in {"equivalent-entities", "different-entities"}
            else '<meta property="og:image:alt" content="Fixture social preview">',
        ),
        ("og:image:width", '<meta property="og:image:width" content="1536">'),
        ("og:image:height", '<meta property="og:image:height" content="1024">'),
        ("og:image:type", '<meta property="og:image:type" content="image/png">'),
        ("twitter:image", f'<meta name="twitter:image" content="{image_url}">'),
        (
            "twitter:image:alt",
            '<meta name="twitter:image:alt" content="Fixture &amp; social preview">'
            if duplicate == "equivalent-entities"
            else '<meta name="twitter:image:alt" content="Fixture social preview">',
        ),
    ]
    mixed_duplicates = {
        "og:image": "identical",
        "og:image:alt": "conflict",
        "og:image:width": "conflict",
        "twitter:image": "conflict",
        "twitter:image:alt": "identical",
    }
    if duplicate == "identical":
        duplicate_modes = {key: "identical" for key in SOCIAL_CARD_DUPLICATE_KEYS}
    elif duplicate == "equivalent-entities":
        duplicate_modes = {"og:image:alt": "equivalent-entities"}
    elif duplicate == "different-entities":
        duplicate_modes = {"og:image:alt": "different-entities"}
    elif duplicate == "equivalent-url-entities":
        duplicate_modes = {
            "og:image": "equivalent-url-entities",
            "twitter:image": "equivalent-url-entities",
        }
    elif duplicate == "different-url-entities":
        duplicate_modes = {"og:image": "different-url-entities"}
    elif duplicate == "mixed":
        duplicate_modes = mixed_duplicates
    elif duplicate == "all-conflict":
        duplicate_modes = {key: "conflict" for key in SOCIAL_CARD_DUPLICATE_KEYS}
    elif duplicate == "three-values":
        duplicate_modes = {"og:image": "three-values"}
    elif duplicate == "repeated-conflict":
        duplicate_modes = {"og:image": "repeated-conflict"}
    elif duplicate is not None:
        duplicate_key = "og:image" if duplicate == "conflict" else duplicate
        duplicate_modes = {duplicate_key: "conflict"}
    else:
        duplicate_modes = {}
    unknown_keys = duplicate_modes.keys() - set(SOCIAL_CARD_DUPLICATE_KEYS)
    if unknown_keys:
        raise ValueError(f"unknown social-card duplicate key: {sorted(unknown_keys)[0]}")
    tags = []
    for key, tag in fields:
        tags.append(tag)
        if key in duplicate_modes:
            if duplicate_modes[key] == "identical":
                tags.append(tag)
            elif duplicate_modes[key] == "equivalent-entities":
                tags.append(
                    '<meta property="og:image:alt" content="Fixture &#38; social preview">'
                )
            elif duplicate_modes[key] == "different-entities":
                tags.append(
                    '<meta property="og:image:alt" content="Fixture &#38; distinct social preview">'
                )
            elif duplicate_modes[key] in {
                "equivalent-url-entities",
                "different-url-entities",
            }:
                prefix = f'property="{key}"' if key.startswith("og:") else f'name="{key}"'
                value = (
                    NUMERIC_ENCODED_SOCIAL_IMAGE_URL
                    if duplicate_modes[key] == "equivalent-url-entities"
                    else DIFFERENT_ENCODED_SOCIAL_IMAGE_URL
                )
                tags.append(f'<meta {prefix} content="{value}">')
            elif duplicate_modes[key] == "three-values":
                tags.extend(
                    f'<meta property="{key}" content="{value}">'
                    for value in THREE_SOCIAL_IMAGE_VALUES[1:]
                )
            elif duplicate_modes[key] == "repeated-conflict":
                tags.extend(
                    f'<meta property="{key}" content="{value}">'
                    for value in REPEATED_CONFLICT_VALUES[1:]
                )
            else:
                prefix = f'property="{key}"' if key.startswith("og:") else f'name="{key}"'
                value = CONFLICTING_SOCIAL_VALUES[key]
                tags.append(f'<meta {prefix} content="{value}">')
    return "\n".join(tags)


def site_fixture_html(*, duplicate: str | None = None, noindex: bool = False) -> str:
    robots = "noindex, follow" if noindex else "index, follow"
    theme_url = MODULE.current_content_hashed_url("/assets/css/theme.css")
    app_url = MODULE.current_content_hashed_url("/assets/js/app.js")
    assert theme_url and app_url
    return f"""<!doctype html>
<html lang="en">
<head>
  <title>Fixture page</title>
  <meta name="description" content="Fixture page">
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="https://overkillhill.com/fixture/">
  <link rel="alternate" type="application/atom+xml" href="/feed.xml">
  <link rel="stylesheet" href="{theme_url}">
  {social_card_tags(duplicate=duplicate)}
</head>
<body>
  <h1>Fixture page</h1>
  <script src="{app_url}"></script>
</body>
</html>
"""


def locale_fixture_html(
    *,
    route: str,
    locale: str,
    source_route: str = "/",
    duplicate: str | None = None,
    noindex: bool = False,
) -> str:
    robots = "noindex, follow" if noindex else "index, follow"
    canonical = f"https://overkillhill.com{route}"
    alternate_source = f"https://overkillhill.com{source_route}"
    return f"""<!doctype html>
<html lang="{locale}">
<head>
  <title>Locale fixture</title>
  <meta name="robots" content="{robots}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:url" content="{canonical}">
  <link rel="alternate" hreflang="{locale}" href="{canonical}">
  <link rel="alternate" hreflang="en" href="{alternate_source}">
  <link rel="alternate" hreflang="x-default" href="{alternate_source}">
  {social_card_tags(duplicate=duplicate)}
</head>
<body><h1>Locale fixture</h1></body>
</html>
"""


def source_fixture_html(route: str = "/") -> str:
    canonical = f"https://overkillhill.com{route}"
    target = f"https://overkillhill.com/fr{route}" if route != "/" else "https://overkillhill.com/fr/"
    return """<!doctype html>
<html lang="en">
<head>
  <link rel="canonical" href="{canonical}">
  <meta property="og:url" content="{canonical}">
  <link rel="alternate" hreflang="en" href="{canonical}">
  <link rel="alternate" hreflang="fr" href="{target}">
  <link rel="alternate" hreflang="x-default" href="{canonical}">
</head>
<body><h1>Source fixture</h1></body>
</html>
""".format(canonical=canonical, target=target)


class SocialCardDuplicateTests(unittest.TestCase):
    def test_duplicate_fixture_keys_match_validator_social_card_keys(self):
        self.assertEqual(MODULE.SOCIAL_CARD_META_KEYS, SOCIAL_CARD_DUPLICATE_KEYS)

    def test_conflicting_duplicate_reports_metadata_key_and_page(self):
        findings = MODULE.validate_duplicate_social_card_metadata(
            "fr/projects/index.html",
            {
                "og:image": ["https://example.test/old.png", "https://example.test/new.png"],
                "twitter:image": ["https://example.test/card.png"],
            },
        )

        self.assertEqual(1, len(findings))
        self.assertEqual("fr/projects/index.html", findings[0].page)
        self.assertIn("meta:og:image", findings[0].msg)
        self.assertIn("old.png", findings[0].msg)
        self.assertIn("new.png", findings[0].msg)

    def test_identical_duplicate_is_not_conflicting(self):
        findings = MODULE.validate_duplicate_social_card_metadata(
            "fr/projects/index.html",
            {key: [value, value] for key, value in SOCIAL_CARD_VALUES.items()},
        )

        self.assertEqual([], findings)

    def test_noindex_locale_page_does_not_enter_social_card_contract(self):
        parser = MODULE.TagCounter()
        parser.feed(
            '<meta name="robots" content="noindex, follow">'
            '<meta property="og:image" content="https://example.test/old.png">'
            '<meta property="og:image" content="https://example.test/new.png">'
        )

        findings = MODULE.validate_generated_seo(
            ROOT / "de/projects/index.html",
            parser,
            None,
            {"indexable": False},
        )

        self.assertEqual([], findings)

    def _run_site_command(
        self,
        *,
        duplicate: str | None,
        noindex: bool,
        include_noindex_conflict: bool = False,
        include_second_indexable_conflict: bool = False,
    ) -> tuple[int, str, str]:
        with tempfile.TemporaryDirectory(dir=ROOT, prefix=".social-card-site-") as directory:
            page = Path(directory) / "index.html"
            page.write_text(site_fixture_html(duplicate=duplicate, noindex=noindex), encoding="utf-8")
            relative_page = page.relative_to(ROOT).as_posix()
            route = MODULE.html_to_route(page)
            pages = [page]
            locale_pages = {}
            if noindex:
                locale_pages[relative_page] = {
                    "indexable": False,
                    "metadata_source": "localized-page",
                }
            if include_noindex_conflict:
                noindex_page = Path(directory) / "noindex" / "index.html"
                noindex_page.parent.mkdir(parents=True)
                noindex_page.write_text(
                    site_fixture_html(duplicate=duplicate, noindex=True),
                    encoding="utf-8",
                )
                pages.append(noindex_page)
                locale_pages[noindex_page.relative_to(ROOT).as_posix()] = {
                    "indexable": False,
                    "metadata_source": "localized-page",
                }
            second_page = None
            if include_second_indexable_conflict:
                second_page = Path(directory) / "second" / "index.html"
                second_page.parent.mkdir(parents=True)
                second_page.write_text(
                    site_fixture_html(duplicate=duplicate, noindex=False),
                    encoding="utf-8",
                )
                pages.append(second_page)
            manifest_page = {
                "path": relative_page,
                "route": route,
                "meta:robots": "noindex, follow" if noindex else "index, follow",
                "meta:og:image": SOCIAL_IMAGE,
                "meta:og:image:alt": "Fixture social preview",
                "meta:og:image:width": "1536",
                "meta:og:image:height": "1024",
                "meta:og:image:type": "image/png",
                "meta:twitter:image": SOCIAL_IMAGE,
                "meta:twitter:image:alt": "Fixture social preview",
            }
            manifest_pages = [] if noindex else [manifest_page]
            sitemap_urls = [] if noindex else [MODULE.SITE_ORIGIN + route]
            if second_page is not None:
                second_route = MODULE.html_to_route(second_page)
                manifest_pages.append({
                    **manifest_page,
                    "path": second_page.relative_to(ROOT).as_posix(),
                    "route": second_route,
                })
                sitemap_urls.append(MODULE.SITE_ORIGIN + second_route)
            stdout = io.StringIO()
            stderr = io.StringIO()
            patches = [
                patch.object(MODULE, "find_html_files", return_value=pages),
                patch.object(
                    MODULE,
                    "load_sitemap_entries",
                    return_value={url: None for url in sitemap_urls},
                ),
                patch.object(
                    MODULE,
                    "load_source_manifest",
                    return_value=(manifest_pages, []),
                ),
                patch.object(
                    MODULE,
                    "load_locale_seo_contract",
                    return_value=(locale_pages, []),
                ),
                patch.object(MODULE, "validate_source_seo_contract", return_value=[]),
                patch.object(MODULE, "validate_article_jsonld_source", return_value=[]),
                patch.object(MODULE, "validate_organization_source", return_value=[]),
                patch.object(MODULE, "validate_heat_guide_chain", return_value=[]),
                patch.object(MODULE, "validate_writing_release_alignment", return_value=[]),
                patch.object(MODULE, "validate_sitemap_inventory", return_value=[]),
                patch.object(MODULE, "validate_csp_hashes", return_value=[]),
                patch.object(MODULE, "validate_mermaid_runtime", return_value=[]),
                patch.object(MODULE, "validate_mermaid_version_pin", return_value=[]),
                patch.object(MODULE, "validate_mermaid_csp_alignment", return_value=[]),
                patch.object(MODULE, "validate_brand_theme_metadata", return_value=[]),
                patch.object(MODULE, "validate_organization_nodes", return_value=[]),
                patch.object(MODULE, "run_mtb_version_check", return_value=0),
                patch.object(MODULE, "run_banner_check", return_value=0),
                patch.object(MODULE, "run_voice_lint", return_value=0),
            ]
            for active_patch in patches:
                active_patch.start()
            try:
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    exit_code = MODULE.main()
            finally:
                for active_patch in reversed(patches):
                    active_patch.stop()
            return exit_code, stdout.getvalue(), stderr.getvalue()

    def test_site_release_command_reports_conflicting_duplicate_page_and_key(self):
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                exit_code, stdout, stderr = self._run_site_command(
                    duplicate=key,
                    noindex=False,
                )

                self.assertEqual(1, exit_code)
                output = stdout + stderr
                self.assertIn("index.html", output)
                self.assertIn(f"meta:{key}", output)
                self.assertIn("conflicting duplicate social-card metadata", output)

    def test_site_release_command_allows_identical_duplicates(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="identical",
            noindex=False,
        )

        self.assertEqual(0, exit_code, stdout + stderr)

    def test_site_release_command_allows_equivalent_entity_encoded_duplicates(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="equivalent-entities",
            noindex=False,
        )

        self.assertEqual(0, exit_code, stdout + stderr)

    def test_site_release_command_accepts_equivalent_encoded_image_urls(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="equivalent-url-entities",
            noindex=False,
        )

        self.assertEqual(0, exit_code, stdout + stderr)

    def test_site_release_command_flags_different_decoded_image_urls(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="different-url-entities",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertIn("index.html", output)
        self.assertIn(
            "conflicting duplicate social-card metadata for meta:og:image: "
            f"[{ENCODED_SOCIAL_IMAGE_URL.replace('&amp;', '&')!r}, "
            f"{DIFFERENT_ENCODED_SOCIAL_IMAGE_URL.replace('&#38;', '&')!r}]",
            output,
        )

    def test_site_release_command_flags_different_decoded_entity_descriptions(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="different-entities",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertIn("index.html", output)
        self.assertIn(
            "conflicting duplicate social-card metadata for meta:og:image:alt: "
            "['Fixture & social preview', 'Fixture & distinct social preview']",
            output,
        )

    def test_site_release_command_reports_each_mixed_duplicate_conflict(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="mixed",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertEqual(
            len(MIXED_CONFLICTING_KEYS),
            output.count("conflicting duplicate social-card metadata for meta:"),
            output,
        )
        for key in MIXED_CONFLICTING_KEYS:
            self.assertEqual(
                1,
                output.count(f"conflicting duplicate social-card metadata for meta:{key}:"),
                output,
            )

    def test_site_release_command_reports_all_social_card_field_conflicts(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="all-conflict",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertEqual(
            len(SOCIAL_CARD_DUPLICATE_KEYS),
            output.count("conflicting duplicate social-card metadata for meta:"),
            output,
        )
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                self.assertEqual(
                    1,
                    output.count(f"conflicting duplicate social-card metadata for meta:{key}: "),
                    output,
                )

    def test_site_release_command_reports_every_value_for_one_field(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="three-values",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertIn(
            f"conflicting duplicate social-card metadata for meta:og:image: "
            f"{list(THREE_SOCIAL_IMAGE_VALUES)!r}",
            output,
        )

    def test_site_release_command_reports_conflict_after_repeated_identical_values(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="repeated-conflict",
            noindex=False,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertIn("index.html", output)
        self.assertIn(
            f"conflicting duplicate social-card metadata for meta:og:image: "
            f"{list(REPEATED_CONFLICT_VALUES)!r}",
            output,
        )

    def test_site_release_command_exempts_noindex_pilot_duplicates_for_each_field(self):
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                exit_code, stdout, stderr = self._run_site_command(
                    duplicate=key,
                    noindex=True,
                )

                output = stdout + stderr
                self.assertEqual(0, exit_code, output)
                self.assertNotIn("conflicting duplicate social-card metadata", output)

    def test_site_release_noindex_exemption_does_not_hide_indexable_page_conflict(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="og:image",
            noindex=False,
            include_noindex_conflict=True,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        self.assertIn("index.html", output)
        self.assertIn("meta:og:image", output)
        conflict_lines = [
            line for line in output.splitlines()
            if "conflicting duplicate social-card metadata" in line
        ]
        self.assertEqual(1, len(conflict_lines), output)
        self.assertIn("index.html:", conflict_lines[0])
        self.assertNotIn("noindex/index.html", conflict_lines[0])

    def test_site_release_reports_same_field_conflicts_on_both_pages(self):
        exit_code, stdout, stderr = self._run_site_command(
            duplicate="og:image",
            noindex=False,
            include_second_indexable_conflict=True,
        )

        output = stdout + stderr
        self.assertEqual(1, exit_code)
        conflict_lines = [
            line for line in output.splitlines()
            if "conflicting duplicate social-card metadata for meta:og:image: " in line
        ]
        self.assertTrue(
            any(
                "/index.html:" in line and "/second/index.html:" not in line
                for line in conflict_lines
            ),
            output,
        )
        self.assertTrue(any("/second/index.html:" in line for line in conflict_lines), output)
        self.assertTrue(all("conflicting-card.png" in line for line in conflict_lines), output)

    def _run_locale_command(
        self,
        *,
        duplicate: str | None,
        noindex: bool,
        include_noindex_conflict: bool = False,
        include_second_indexable_conflict: bool = False,
    ) -> tuple[int, str]:
        with tempfile.TemporaryDirectory(prefix="social-card-locale-") as directory:
            root = Path(directory)
            source = root / "index.html"
            target = root / "fr" / "index.html"
            source.parent.mkdir(parents=True, exist_ok=True)
            target.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(source_fixture_html(), encoding="utf-8")
            target.write_text(
                locale_fixture_html(
                    route="/fr/",
                    locale="fr",
                    duplicate=duplicate,
                    noindex=noindex,
                ),
                encoding="utf-8",
            )
            pages = [
                {
                    "source_route": "/",
                    "target_route": "/fr/",
                    "source_path": source.relative_to(root).as_posix(),
                    "target_path": target.relative_to(root).as_posix(),
                    "indexable": not noindex,
                    "metadata_source": "localized-page",
                }
            ]
            if include_noindex_conflict:
                source_about = root / "about" / "index.html"
                target_about = root / "fr" / "about" / "index.html"
                source_about.parent.mkdir(parents=True, exist_ok=True)
                target_about.parent.mkdir(parents=True, exist_ok=True)
                source_about.write_text(source_fixture_html("/about/"), encoding="utf-8")
                target_about.write_text(
                    locale_fixture_html(
                        route="/fr/about/",
                        locale="fr",
                        source_route="/about/",
                        duplicate=duplicate,
                        noindex=True,
                    ),
                    encoding="utf-8",
                )
                pages.append({
                    "source_route": "/about/",
                    "target_route": "/fr/about/",
                    "source_path": source_about.relative_to(root).as_posix(),
                    "target_path": target_about.relative_to(root).as_posix(),
                    "indexable": False,
                    "metadata_source": "localized-page",
                })
            if include_second_indexable_conflict:
                source_second = root / "second" / "index.html"
                target_second = root / "fr" / "second" / "index.html"
                source_second.parent.mkdir(parents=True, exist_ok=True)
                target_second.parent.mkdir(parents=True, exist_ok=True)
                source_second.write_text(source_fixture_html("/second/"), encoding="utf-8")
                target_second.write_text(
                    locale_fixture_html(
                        route="/fr/second/",
                        locale="fr",
                        source_route="/second/",
                        duplicate=duplicate,
                        noindex=False,
                    ),
                    encoding="utf-8",
                )
                pages.append({
                    "source_route": "/second/",
                    "target_route": "/fr/second/",
                    "source_path": source_second.relative_to(root).as_posix(),
                    "target_path": target_second.relative_to(root).as_posix(),
                    "indexable": True,
                    "metadata_source": "localized-page",
                })
            manifest = root / "manifest.json"
            manifest.write_text(
                json.dumps(
                    {
                        "status": "published",
                        "target_locale": "fr",
                        "indexable": not noindex,
                        "metadata_source": "localized-page",
                        "pages": pages,
                    }
                ),
                encoding="utf-8",
            )
            sitemap = root / "sitemap.xml"
            sitemap_sources = [page["source_route"] for page in pages]
            sitemap_targets = [page["target_route"] for page in pages if page["indexable"]]
            sitemap_entries = "".join(
                f"<url><loc>https://overkillhill.com{route}</loc></url>"
                for route in sitemap_sources + sitemap_targets
            )
            sitemap.write_text(
                """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  {entries}
</urlset>
""".format(entries=sitemap_entries),
                encoding="utf-8",
            )
            search_index = root / "search-index.json"
            search_index.write_text(
                json.dumps(
                    {
                        "locale": "fr",
                        "count": len(sitemap_targets),
                        "entries": [{"url": route} for route in sitemap_targets],
                    }
                ),
                encoding="utf-8",
            )
            stdout = io.StringIO()
            stderr = io.StringIO()
            validate_fixture = partial(LOCALE_MODULE.validate, root=root)
            with (
                patch.object(LOCALE_MODULE, "validate", validate_fixture),
                redirect_stdout(stdout),
                redirect_stderr(stderr),
            ):
                exit_code = LOCALE_MODULE.main(
                    [
                        "--manifest",
                        str(manifest),
                        "--sitemap",
                        str(sitemap),
                        "--search-index",
                        str(search_index),
                    ]
                )
            return exit_code, stdout.getvalue() + stderr.getvalue()

    def test_locale_release_command_reports_conflicting_duplicate_page_and_key(self):
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                exit_code, output = self._run_locale_command(
                    duplicate=key,
                    noindex=False,
                )

                self.assertEqual(1, exit_code)
                self.assertIn("index.html", output)
                self.assertIn(f"meta:{key}", output)
                self.assertIn("conflicting duplicate social-card metadata", output)

    def test_locale_release_command_allows_identical_duplicates(self):
        exit_code, output = self._run_locale_command(
            duplicate="identical",
            noindex=False,
        )

        self.assertEqual(0, exit_code, output)

    def test_locale_release_command_allows_equivalent_entity_encoded_duplicates(self):
        exit_code, output = self._run_locale_command(
            duplicate="equivalent-entities",
            noindex=False,
        )

        self.assertEqual(0, exit_code, output)

    def test_locale_release_command_accepts_equivalent_encoded_image_urls(self):
        exit_code, output = self._run_locale_command(
            duplicate="equivalent-url-entities",
            noindex=False,
        )

        self.assertEqual(0, exit_code, output)

    def test_locale_release_command_flags_different_decoded_image_urls(self):
        exit_code, output = self._run_locale_command(
            duplicate="different-url-entities",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertIn("fr/index.html", output)
        self.assertIn(
            "conflicting duplicate social-card metadata for meta:og:image: "
            f"[{ENCODED_SOCIAL_IMAGE_URL.replace('&amp;', '&')!r}, "
            f"{DIFFERENT_ENCODED_SOCIAL_IMAGE_URL.replace('&#38;', '&')!r}]",
            output,
        )

    def test_locale_release_command_flags_different_decoded_entity_descriptions(self):
        exit_code, output = self._run_locale_command(
            duplicate="different-entities",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertIn("fr/index.html", output)
        self.assertIn(
            "conflicting duplicate social-card metadata for meta:og:image:alt: "
            "['Fixture & social preview', 'Fixture & distinct social preview']",
            output,
        )

    def test_locale_release_command_reports_each_mixed_duplicate_conflict(self):
        exit_code, output = self._run_locale_command(
            duplicate="mixed",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertEqual(
            len(MIXED_CONFLICTING_KEYS),
            output.count("conflicting duplicate social-card metadata for meta:"),
            output,
        )
        for key in MIXED_CONFLICTING_KEYS:
            self.assertEqual(
                1,
                output.count(f"conflicting duplicate social-card metadata for meta:{key}:"),
                output,
            )

    def test_locale_release_command_reports_all_social_card_field_conflicts(self):
        exit_code, output = self._run_locale_command(
            duplicate="all-conflict",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertEqual(
            len(SOCIAL_CARD_DUPLICATE_KEYS),
            output.count("conflicting duplicate social-card metadata for meta:"),
            output,
        )
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                self.assertEqual(
                    1,
                    output.count(f"conflicting duplicate social-card metadata for meta:{key}: "),
                    output,
                )

    def test_locale_release_command_reports_every_value_for_one_field(self):
        exit_code, output = self._run_locale_command(
            duplicate="three-values",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertIn(
            f"conflicting duplicate social-card metadata for meta:og:image: "
            f"{list(THREE_SOCIAL_IMAGE_VALUES)!r}",
            output,
        )

    def test_locale_release_command_reports_conflict_after_repeated_identical_values(self):
        exit_code, output = self._run_locale_command(
            duplicate="repeated-conflict",
            noindex=False,
        )

        self.assertEqual(1, exit_code)
        self.assertIn("fr/index.html", output)
        self.assertIn(
            f"conflicting duplicate social-card metadata for meta:og:image: "
            f"{list(REPEATED_CONFLICT_VALUES)!r}",
            output,
        )

    def test_locale_release_command_exempts_noindex_pilot_duplicates_for_each_field(self):
        for key in SOCIAL_CARD_DUPLICATE_KEYS:
            with self.subTest(key=key):
                exit_code, output = self._run_locale_command(
                    duplicate=key,
                    noindex=True,
                )

                self.assertEqual(0, exit_code, output)
                self.assertNotIn("conflicting duplicate social-card metadata", output)

    def test_locale_release_noindex_exemption_does_not_hide_indexable_page_conflict(self):
        exit_code, output = self._run_locale_command(
            duplicate="og:image",
            noindex=False,
            include_noindex_conflict=True,
        )

        self.assertEqual(1, exit_code)
        self.assertIn("fr/index.html", output)
        self.assertIn("meta:og:image", output)
        self.assertEqual(1, output.count("conflicting duplicate social-card metadata"))
        self.assertNotIn("fr/about/index.html", output)

    def test_locale_release_reports_same_field_conflicts_on_both_pages(self):
        exit_code, output = self._run_locale_command(
            duplicate="og:image",
            noindex=False,
            include_second_indexable_conflict=True,
        )

        self.assertEqual(1, exit_code)
        conflict_lines = [
            line for line in output.splitlines()
            if "conflicting duplicate social-card metadata for meta:og:image: " in line
        ]
        self.assertTrue(
            any(line.strip().startswith("- fr/index.html:") for line in conflict_lines),
            output,
        )
        self.assertTrue(
            any(line.strip().startswith("- fr/second/index.html:") for line in conflict_lines),
            output,
        )
        self.assertTrue(all("conflicting-card.png" in line for line in conflict_lines), output)


if __name__ == "__main__":
    unittest.main()

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SITE_VALIDATOR = ROOT / "scripts" / "validate-site.py"
LOCALE_CHECKER = ROOT / "scripts" / "check-locale-links.py"

HELPER_SCRIPTS = (
    "csp.py",
    "generate-csp.py",
    "brand_theme.py",
    "public_page_boundary.py",
    "sitemap_xml.py",
    "article_release.py",
    "generate-theme-controls.py",
    "check-mtb-version.py",
    "check-banner.py",
    "lint-voice.py",
)

SOCIAL_IMAGE = (
    "https://overkillhill.com/assets/img/og/"
    "murderbird-v2-brand-share-1200x630.png"
)
SOCIAL_ALT = "Fixture social preview"


def hashed_url(path: Path, route: str) -> str:
    digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:8]
    return f"{route}?v={digest}"


def organization_json() -> str:
    return json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "Organization",
            "@id": "https://overkillhill.com/#organization",
            "name": "OverKill Hill P³™",
            "url": "https://overkillhill.com/",
            "logo": {
                "@type": "ImageObject",
                "url": "https://overkillhill.com/assets/img/favicons/murderbird-v2-icon-1024.png",
                "width": 1024,
                "height": 1024,
            },
            "sameAs": [
                "https://www.linkedin.com/company/overkillhillp3",
                "https://facebook.com/OverKillHillP3/",
                "https://x.com/OverKillHillP3",
                "https://www.youtube.com/@OverKillHillP3",
                "https://ko-fi.com/overkillhillp3",
                "https://pro.fiverr.com/s/VYKPpoB",
            ],
        }
    )


def site_page(*, duplicate_social_image: bool = False) -> str:
    image_tags = (
        f'<meta property="og:image" content="{SOCIAL_IMAGE}">\n'
        + (
            f'  <meta property="og:image" content="https://example.test/old.png">\n'
            if duplicate_social_image
            else ""
        )
        + f'  <meta property="og:image:alt" content="{SOCIAL_ALT}">\n'
        '  <meta property="og:image:width" content="1200">\n'
        '  <meta property="og:image:height" content="630">\n'
        '  <meta property="og:image:type" content="image/png">\n'
        f'  <meta property="twitter:image" content="{SOCIAL_IMAGE}">\n'
        f'  <meta property="twitter:image:alt" content="{SOCIAL_ALT}">\n'
    )
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta name="description" content="A release entrypoint fixture.">
  <title>Release entrypoint fixture</title>
  <link rel="canonical" href="https://overkillhill.com/">
  <meta property="og:url" content="https://overkillhill.com/">
  <meta property="og:type" content="website">
{image_tags}  <script type="application/ld+json">{organization_json()}</script>
  <link rel="stylesheet" href="{hashed_url(THEME, "/assets/css/theme.css")}">
  <script src="{hashed_url(APP, "/assets/js/app.js")}"></script>
</head>
<body><h1>Release entrypoint fixture</h1><!-- G-VJ1BKXS27H --></body>
</html>
"""


def locale_page(*, duplicate_social_image: bool = False) -> str:
    image_tags = (
        f'  <meta property="og:image" content="{SOCIAL_IMAGE}">\n'
        + (
            '  <meta property="og:image" content="https://example.test/old.png">\n'
            if duplicate_social_image
            else ""
        )
        + f'  <meta property="og:image:alt" content="{SOCIAL_ALT}">\n'
        '  <meta property="og:image:width" content="1200">\n'
        '  <meta property="og:image:height" content="630">\n'
        '  <meta property="og:image:type" content="image/png">\n'
        f'  <meta property="twitter:image" content="{SOCIAL_IMAGE}">\n'
        f'  <meta property="twitter:image:alt" content="{SOCIAL_ALT}">\n'
    )
    return f"""<!doctype html>
<html lang="fr">
<head>
  <meta name="description" content="A localized release entrypoint fixture.">
  <title>Localized release entrypoint fixture</title>
  <link rel="canonical" href="https://overkillhill.com/fr/">
  <meta property="og:url" content="https://overkillhill.com/fr/">
  <link rel="alternate" hreflang="fr" href="https://overkillhill.com/fr/">
  <link rel="alternate" hreflang="en" href="https://overkillhill.com/">
  <link rel="alternate" hreflang="x-default" href="https://overkillhill.com/">
{image_tags}  <script type="application/ld+json">{organization_json()}</script>
</head>
<body><h1>Localized release entrypoint fixture</h1><!-- G-VJ1BKXS27H --></body>
</html>
"""


def release_alignment_page(label: str) -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
  <meta name="description" content="A release alignment fixture.">
  <meta name="robots" content="noindex, follow">
  <title>Release alignment fixture</title>
  <link rel="canonical" href="https://overkillhill.com/">
  <link rel="stylesheet" href="{hashed_url(THEME, "/assets/css/theme.css")}">
  <script src="{hashed_url(APP, "/assets/js/app.js")}"></script>
  <script type="application/ld+json">{organization_json()}</script>
</head>
<body><h1>Release alignment fixture</h1><!-- G-VJ1BKXS27H -->
<span class="writing-card-kicker--featured">{label}</span>
</body>
</html>
"""


THEME = ROOT / "assets" / "css" / "theme.css"
APP = ROOT / "assets" / "js" / "app.js"


class ReleaseEntrypointSmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory(prefix="release-entrypoints-")
        self.fixture = Path(self.temp.name)
        (self.fixture / "scripts").mkdir()
        (self.fixture / "config").mkdir()
        (self.fixture / "assets" / "css").mkdir(parents=True)
        (self.fixture / "assets" / "js").mkdir(parents=True)
        (self.fixture / "assets" / "img" / "og").mkdir(parents=True)
        (self.fixture / "assets" / "partials").mkdir(parents=True)
        (self.fixture / "assets" / "vendor" / "mermaid").mkdir(parents=True)
        (self.fixture / "site-src").mkdir()
        (self.fixture / "i18n" / "pilot").mkdir(parents=True)

        shutil.copy2(SITE_VALIDATOR, self.fixture / "scripts" / SITE_VALIDATOR.name)
        shutil.copy2(LOCALE_CHECKER, self.fixture / "scripts" / LOCALE_CHECKER.name)
        for name in HELPER_SCRIPTS:
            shutil.copy2(ROOT / "scripts" / name, self.fixture / "scripts" / name)
        shutil.copy2(ROOT / "_headers", self.fixture / "_headers")
        shutil.copy2(ROOT / "config" / "brand-theme-contract.json", self.fixture / "config" / "brand-theme-contract.json")
        shutil.copy2(THEME, self.fixture / "assets" / "css" / "theme.css")
        shutil.copy2(APP, self.fixture / "assets" / "js" / "app.js")
        shutil.copy2(
            ROOT / "assets" / "js" / "mermaid-init.js",
            self.fixture / "assets" / "js" / "mermaid-init.js",
        )
        shutil.copy2(
            ROOT / "assets" / "img" / "og" / "murderbird-v2-brand-share-1200x630.png",
            self.fixture / "assets" / "img" / "og" / "murderbird-v2-brand-share-1200x630.png",
        )
        shutil.copy2(ROOT / "assets" / "partials" / "head.html", self.fixture / "assets" / "partials" / "head.html")

        (self.fixture / "scripts" / "check-mtb-version.py").write_text(
            "print('fixture MTB check skipped')\n",
            encoding="utf-8",
        )
        (self.fixture / "scripts" / "check-banner.py").write_text(
            "print('fixture banner check skipped')\n",
            encoding="utf-8",
        )
        (self.fixture / "scripts" / "lint-voice.py").write_text(
            "print('fixture voice check skipped')\n",
            encoding="utf-8",
        )
        (self.fixture / "assets" / "vendor" / "mermaid" / "mermaid.esm.min.mjs").write_text(
            "// fixture Mermaid 1.2.3\n",
            encoding="utf-8",
        )
        (self.fixture / "assets" / "vendor" / "mermaid" / "VERSION").write_text(
            "1.2.3\n",
            encoding="utf-8",
        )
        self._write_site_contract()
        self._write_locale_fixture()
        subprocess.run(
            ["git", "init", "--quiet"],
            cwd=self.fixture,
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            ["git", "add", "index.html", "fr/index.html"],
            cwd=self.fixture,
            check=True,
            capture_output=True,
            text=True,
        )

    def tearDown(self) -> None:
        self.temp.cleanup()

    def _write_site_contract(self) -> None:
        page_metadata = {
            "path": "index.html",
            "route": "/",
            "meta:robots": "index, follow",
            "meta:description": "A release entrypoint fixture.",
            "meta:og:type": "website",
            "meta:og:url": "https://overkillhill.com/",
            "meta:og:image": SOCIAL_IMAGE,
            "meta:og:image:alt": SOCIAL_ALT,
            "meta:og:image:width": "1200",
            "meta:og:image:height": "630",
            "meta:og:image:type": "image/png",
            "meta:twitter:image": SOCIAL_IMAGE,
            "meta:twitter:image:alt": SOCIAL_ALT,
        }
        pages = [page_metadata] + [
            {
                "path": "writings/index.html",
                "route": "/writings/",
                "meta:robots": "noindex, follow",
            },
            {
                "path": "writings/first-diagram-is-a-liar/index.html",
                "route": "/writings/first-diagram-is-a-liar/",
                "meta:robots": "noindex, follow",
            },
        ]
        (self.fixture / "site-src" / "pages.json").write_text(
            json.dumps({"pages": pages}),
            encoding="utf-8",
        )
        (self.fixture / "i18n" / "pilot" / "manifest.json").write_text(
            json.dumps({"locales": {}}),
            encoding="utf-8",
        )
        (self.fixture / "site-src" / "pages" / "writings").mkdir(parents=True)
        (self.fixture / "writings" / "first-diagram-is-a-liar").mkdir(parents=True)
        for path in (
            self.fixture / "site-src" / "pages" / "writings" / "index.main.html",
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                '<span class="writing-card-kicker--featured">Article v1.0:</span>',
                encoding="utf-8",
            )
        for path in (
            self.fixture / "site-src" / "pages" / "writings" / "first-diagram-is-a-liar" / "index.main.html",
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("<span>Article v1.0: Fixture article</span>", encoding="utf-8")
        (self.fixture / "writings" / "index.html").write_text(
            release_alignment_page("Article v1.0:"),
            encoding="utf-8",
        )
        (self.fixture / "writings" / "first-diagram-is-a-liar" / "index.html").write_text(
            release_alignment_page("Article v1.0: Fixture article"),
            encoding="utf-8",
        )
        (self.fixture / "index.html").write_text(site_page(), encoding="utf-8")
        (self.fixture / "sitemap.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://overkillhill.com/</loc></url>
</urlset>
""",
            encoding="utf-8",
        )

    def _write_locale_fixture(self) -> None:
        (self.fixture / "fr").mkdir()
        (self.fixture / "fr" / "index.html").write_text(
            locale_page(duplicate_social_image=True),
            encoding="utf-8",
        )
        manifest = {
            "target_locales": ["fr"],
            "locales": {
                "fr": {
                    "status": "published",
                    "indexable": True,
                    "metadata_source": "localized-page",
                    "pages": [
                        {
                            "source_route": "/",
                            "target_route": "/fr/",
                            "source_path": "index.html",
                            "target_path": "fr/index.html",
                            "indexable": True,
                            "metadata_source": "localized-page",
                        }
                    ],
                }
            },
        }
        (self.fixture / "locale-manifest.json").write_text(
            json.dumps(manifest),
            encoding="utf-8",
        )
        (self.fixture / "locale-sitemap.xml").write_text(
            """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://overkillhill.com/</loc></url>
  <url><loc>https://overkillhill.com/fr/</loc></url>
</urlset>
""",
            encoding="utf-8",
        )
        (self.fixture / "search-index.fr.json").write_text(
            json.dumps({"locale": "fr", "count": 1, "entries": [{"url": "/fr/"}]}),
            encoding="utf-8",
        )

    def _environment(self) -> dict[str, str]:
        environment = os.environ.copy()
        environment["OKHP3_VALIDATION_ROOT"] = str(self.fixture)
        environment["PYTHONUTF8"] = "1"
        return environment

    def test_locale_checker_reports_malformed_sitemap_without_traceback(self) -> None:
        sitemap = self.fixture / "locale-sitemap.xml"
        sitemap.write_text("<urlset><url><loc>https://example.test/</urlset>", encoding="utf-8")
        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(self.fixture / "locale-manifest.json"),
                "--sitemap",
                str(sitemap),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(f"cannot read sitemap {sitemap}:", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_locale_checker_names_missing_sitemap_without_traceback(self) -> None:
        sitemap = self.fixture / "missing-locale-sitemap.xml"
        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(self.fixture / "locale-manifest.json"),
                "--sitemap",
                str(sitemap),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(f"cannot read sitemap {sitemap}:", result.stderr)
        self.assertIn("No such file or directory", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_validate_site_reports_malformed_sitemap_without_traceback(self) -> None:
        sitemap = self.fixture / "sitemap.xml"
        sitemap.write_text(
            "<urlset><url><loc>https://overkillhill.com/</urlset>",
            encoding="utf-8",
        )

        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        output = result.stdout + result.stderr
        self.assertEqual(1, result.returncode, output)
        self.assertIn("ERRORS (", output)
        self.assertIn(
            "sitemap.xml: sitemap URL entry at position 1 is missing closing </url>",
            output,
        )
        self.assertNotIn("WARN: sitemap.xml not found or empty.", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("ParseError", output)

    def test_validate_site_reports_missing_git_worktree_actionably(self) -> None:
        (self.fixture / ".git").rename(self.fixture / "disabled-git-metadata")
        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode)
        output = result.stdout + result.stderr
        self.assertIn("CSP page inventory requires a Git worktree", output)
        self.assertIn("Run the release validator from the repository checkout", output)
        self.assertIn("Git reported:", output)
        self.assertIn("fatal: not a git repository", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("CalledProcessError", output)

    def test_validate_site_reports_unlaunchable_git_actionably(self) -> None:
        unavailable_bin = self.fixture / "bin-without-git"
        unavailable_bin.mkdir()
        environment = self._environment()
        environment["PATH"] = str(unavailable_bin)

        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode)
        output = result.stdout + result.stderr
        self.assertIn("CSP page inventory requires a Git worktree", output)
        self.assertIn("Run the release validator from the repository checkout", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("FileNotFoundError", output)
        self.assertNotIn("OSError", output)

    def test_generate_csp_reports_unlaunchable_git_actionably(self) -> None:
        unavailable_bin = self.fixture / "bin-without-git"
        unavailable_bin.mkdir()
        environment = self._environment()
        environment["PATH"] = str(unavailable_bin)

        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "generate-csp.py")],
            cwd=self.fixture,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode)
        output = result.stdout + result.stderr
        self.assertEqual("", result.stdout)
        self.assertIn("CSP page inventory requires a Git worktree", output)
        self.assertIn("Run the release validator from the repository checkout", output)
        self.assertIn("Git reported:", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("FileNotFoundError", output)
        self.assertNotIn("OSError", output)

    def test_validate_site_wrapper_preserves_failure_status_and_format(self) -> None:
        shutil.rmtree(self.fixture / "fr")
        subprocess.run(
            ["git", "rm", "--cached", "--quiet", "fr/index.html"],
            cwd=self.fixture,
            check=True,
            capture_output=True,
            text=True,
        )
        page = self.fixture / "index.html"
        page.write_text(site_page(duplicate_social_image=True), encoding="utf-8")
        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        output = result.stdout + result.stderr
        # Missing heat-guide routes are deliberate in this small fixture.
        # Check the wrapper format and the specific social metadata error.
        self.assertRegex(output, r"ERRORS \(\d+\):")
        self.assertIn("index.html: conflicting duplicate social-card metadata", output)
        self.assertIn("meta:og:image", output)
        self.assertRegex(output, r"\d+ error\(s\), \d+ warning\(s\)\.")

    def test_locale_checker_wrapper_preserves_failure_status_and_format(self) -> None:
        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(self.fixture / "locale-manifest.json"),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn("fr/index.html: conflicting duplicate social-card metadata", result.stderr)
        self.assertIn("meta:og:image", result.stderr)

    def test_locale_checker_rejects_repeated_target_locale(self) -> None:
        manifest_path = self.fixture / "locale-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["target_locales"] = ["fr", "fr"]
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")

        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(manifest_path),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(
            "manifest target_locales contains duplicate locale code(s): 'fr'",
            result.stderr,
        )
        self.assertEqual(1, result.stderr.count("duplicate locale code"))
        self.assertNotIn("locale target route is claimed", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_locale_checker_reports_all_unlisted_locale_entries(self) -> None:
        manifest_path = self.fixture / "locale-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["locales"]["de"] = {}
        manifest["locales"]["es"] = {}
        manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        (self.fixture / "fr" / "index.html").write_text(
            locale_page(),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(manifest_path),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(
            "manifest locales contains entries absent from target_locales: 'de', 'es'",
            result.stderr,
        )
        self.assertNotIn("locale 'de' pages", result.stderr)
        self.assertNotIn("locale 'es' pages", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_locale_checker_wrapper_reports_all_duplicate_route_ownership_conflicts(self) -> None:
        root = self.fixture / "duplicate-route-ownership"
        root.mkdir()
        manifest = root / "locale-manifest.json"
        shutil.copy2(
            ROOT / "tests" / "fixtures" / "seo" / "locale-duplicate-target-routes.json",
            manifest,
        )
        data = json.loads(manifest.read_text(encoding="utf-8"))
        fr_page = data["locales"]["fr"]["pages"][0]
        de_page = data["locales"]["de"]["pages"][0]
        data["locales"]["fr"]["pages"].append(
            {
                **fr_page,
                "target_route": "/fr/about/",
                "target_path": "fr/about/index.html",
            }
        )
        data["locales"]["de"]["pages"].insert(
            0,
            {
                **de_page,
                "target_route": "/fr/about/",
                "target_path": "de/about/index.html",
            },
        )
        manifest.write_text(json.dumps(data), encoding="utf-8")
        (root / "index.html").write_text(site_page(), encoding="utf-8")
        sitemap = root / "locale-sitemap.xml"
        sitemap.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://overkillhill.com/</loc></url>"
            "</urlset>",
            encoding="utf-8",
        )
        index_dir = root / "assets" / "data"
        index_dir.mkdir(parents=True)
        for locale in ("de", "fr"):
            (index_dir / f"search-index.{locale}.json").write_text(
                json.dumps({"locale": locale, "count": 0, "entries": []}),
                encoding="utf-8",
            )

        environment = self._environment()
        environment["OKHP3_VALIDATION_ROOT"] = str(root)
        result = subprocess.run(
            [
                sys.executable,
                str(LOCALE_CHECKER),
                "--manifest",
                str(manifest),
                "--sitemap",
                str(sitemap),
            ],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        ownership_findings = [
            line
            for line in result.stderr.splitlines()
            if "locale target route is claimed by multiple locales:" in line
        ]
        self.assertEqual(
            [
                "  - locale target route is claimed by multiple locales: /fr/ (de, fr)",
                "  - locale target route is claimed by multiple locales: /fr/about/ (de, fr)",
            ],
            ownership_findings,
        )

    def test_locale_checker_wrapper_rejects_repeated_route_within_locale(self) -> None:
        root = self.fixture / "duplicate-route-within-locale"
        root.mkdir()
        manifest = root / "locale-manifest.json"
        shutil.copy2(
            ROOT / "tests" / "fixtures" / "seo" / "locale-duplicate-target-routes.json",
            manifest,
        )
        data = json.loads(manifest.read_text(encoding="utf-8"))
        data["locales"]["de"]["pages"][0]["target_route"] = "/de/"
        data["locales"]["fr"]["pages"].append(
            dict(data["locales"]["fr"]["pages"][0])
        )
        manifest.write_text(json.dumps(data), encoding="utf-8")
        (root / "index.html").write_text(site_page(), encoding="utf-8")
        sitemap = root / "locale-sitemap.xml"
        sitemap.write_text(
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
            "<url><loc>https://overkillhill.com/</loc></url>"
            "</urlset>",
            encoding="utf-8",
        )
        index_dir = root / "assets" / "data"
        index_dir.mkdir(parents=True)
        for locale in ("de", "fr"):
            (index_dir / f"search-index.{locale}.json").write_text(
                json.dumps({"locale": locale, "count": 0, "entries": []}),
                encoding="utf-8",
            )

        environment = self._environment()
        environment["OKHP3_VALIDATION_ROOT"] = str(root)
        result = subprocess.run(
            [
                sys.executable,
                str(LOCALE_CHECKER),
                "--manifest",
                str(manifest),
                "--sitemap",
                str(sitemap),
            ],
            cwd=root,
            env=environment,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(
            "  - locale 'fr' declares duplicate target route: /fr/\n",
            result.stderr,
        )
        self.assertNotIn("locale target route is claimed by multiple locales", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_legacy_locale_checker_passes_complete_fixture_at_command_boundary(self) -> None:
        manifest_path = self.fixture / "locale-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        locale = manifest["locales"]["fr"]
        manifest_path.write_text(
            json.dumps(
                {
                    "target_locale": "fr",
                    "status": locale["status"],
                    "indexable": locale["indexable"],
                    "metadata_source": locale["metadata_source"],
                    "pages": locale["pages"],
                }
            ),
            encoding="utf-8",
        )
        (self.fixture / "fr" / "index.html").write_text(
            locale_page(),
            encoding="utf-8",
        )
        source_path = self.fixture / "index.html"
        source_html = source_path.read_text(encoding="utf-8")
        source_path.write_text(
            source_html.replace(
                "</head>",
                '  <link rel="alternate" hreflang="en" href="https://overkillhill.com/">\n'
                '  <link rel="alternate" hreflang="fr" href="https://overkillhill.com/fr/">\n'
                '  <link rel="alternate" hreflang="x-default" href="https://overkillhill.com/">\n'
                "</head>",
            ),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(manifest_path),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(0, result.returncode, result.stdout + result.stderr)
        self.assertEqual(
            f"Locale link check passed: {manifest_path} (fr)\n",
            result.stdout,
        )
        self.assertEqual("", result.stderr)

    def test_legacy_locale_checker_wrapper_preserves_coverage_failures(self) -> None:
        manifest_path = self.fixture / "locale-manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        locale = manifest["locales"]["fr"]
        manifest_path.write_text(
            json.dumps(
                {
                    "target_locale": "fr",
                    "status": locale["status"],
                    "indexable": locale["indexable"],
                    "metadata_source": locale["metadata_source"],
                    "pages": locale["pages"],
                }
            ),
            encoding="utf-8",
        )
        (self.fixture / "fr" / "index.html").write_text(
            locale_page(),
            encoding="utf-8",
        )
        source_path = self.fixture / "index.html"
        source_html = source_path.read_text(encoding="utf-8")
        source_path.write_text(
            source_html.replace(
                "</head>",
                '  <link rel="alternate" hreflang="en" href="https://overkillhill.com/">\n'
                '  <link rel="alternate" hreflang="fr" href="https://overkillhill.com/fr/">\n'
                '  <link rel="alternate" hreflang="x-default" href="https://overkillhill.com/">\n'
                "</head>",
            ),
            encoding="utf-8",
        )

        sitemap_path = self.fixture / "locale-sitemap.xml"
        search_index_path = self.fixture / "search-index.fr.json"
        complete_sitemap = sitemap_path.read_text(encoding="utf-8")
        complete_index = search_index_path.read_text(encoding="utf-8")
        cases = (
            (
                "missing sitemap route",
                complete_sitemap.replace(
                    "  <url><loc>https://overkillhill.com/fr/</loc></url>\n",
                    "",
                ),
                complete_index,
                "indexable locale route is missing from sitemap.xml: /fr/",
            ),
            (
                "missing search-index route",
                complete_sitemap,
                json.dumps({"locale": "fr", "count": 0, "entries": []}),
                "locale search index is missing routes: /fr/",
            ),
        )

        for label, sitemap, search_index, diagnostic in cases:
            with self.subTest(label=label):
                sitemap_path.write_text(sitemap, encoding="utf-8")
                search_index_path.write_text(search_index, encoding="utf-8")
                result = subprocess.run(
                    [
                        sys.executable,
                        str(self.fixture / "scripts" / "check-locale-links.py"),
                        "--manifest",
                        str(manifest_path),
                        "--sitemap",
                        str(sitemap_path),
                        "--search-index",
                        str(search_index_path),
                    ],
                    cwd=self.fixture,
                    env=self._environment(),
                    capture_output=True,
                    text=True,
                    check=False,
                )

                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertEqual("", result.stdout)
                self.assertEqual(
                    f"Locale link check failed:\n  - {diagnostic}\n",
                    result.stderr,
                )

    def test_locale_checker_reports_malformed_or_incomplete_manifest(self) -> None:
        manifest = self.fixture / "locale-manifest.json"
        cases = (
            ("malformed", "{ not valid JSON", "cannot read manifest"),
            ("invalid encoding", b"\xff", "cannot read manifest"),
            ("incomplete", "{}", "invalid locale manifest"),
        )

        for label, content, diagnostic in cases:
            with self.subTest(label=label):
                if isinstance(content, bytes):
                    manifest.write_bytes(content)
                else:
                    manifest.write_text(content, encoding="utf-8")
                result = subprocess.run(
                    [
                        sys.executable,
                        str(self.fixture / "scripts" / "check-locale-links.py"),
                        "--manifest",
                        str(manifest),
                        "--sitemap",
                        str(self.fixture / "locale-sitemap.xml"),
                        "--search-index",
                        str(self.fixture / "search-index.fr.json"),
                    ],
                    cwd=self.fixture,
                    env=self._environment(),
                    capture_output=True,
                    text=True,
                    check=False,
                )

                self.assertEqual(1, result.returncode, result.stdout + result.stderr)
                self.assertEqual("", result.stdout)
                self.assertIn("Locale link check failed:\n", result.stderr)
                self.assertIn(str(manifest), result.stderr)
                self.assertIn(diagnostic, result.stderr)
                self.assertNotIn("Traceback", result.stderr)

    def test_legacy_locale_checker_reports_incomplete_page_declaration(self) -> None:
        manifest_path = self.fixture / "locale-manifest.json"
        manifest_path.write_text(
            json.dumps(
                {
                    "target_locale": "fr",
                    "status": "published",
                    "indexable": True,
                    "metadata_source": "localized-page",
                    "pages": [{"source_route": "/", "target_route": "/fr/"}],
                }
            ),
            encoding="utf-8",
        )
        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(manifest_path),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(
            "manifest page has incomplete route/path fields:",
            result.stderr,
        )
        self.assertNotIn("Traceback", result.stderr)

    def test_locale_checker_reports_invalid_utf8_sitemap_without_traceback(self) -> None:
        sitemap = self.fixture / "locale-sitemap.xml"
        sitemap.write_bytes(b"<urlset>\xff</urlset>")
        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(self.fixture / "locale-manifest.json"),
                "--sitemap",
                str(sitemap),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn(f"sitemap {sitemap} is not valid UTF-8", result.stderr)
        self.assertNotIn("Traceback", result.stderr)
        self.assertNotIn("UnicodeDecodeError", result.stderr)

    def test_validate_site_reports_invalid_utf8_sitemap_without_traceback(self) -> None:
        sitemap = self.fixture / "sitemap.xml"
        sitemap.write_bytes(b"<urlset>\xff</urlset>")
        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        output = result.stdout + result.stderr
        self.assertIn(f"{sitemap}: sitemap is not valid UTF-8", output)
        self.assertNotIn("WARN: sitemap.xml not found or empty.", output)
        self.assertNotIn("Traceback", output)
        self.assertNotIn("UnicodeDecodeError", output)

    def test_validate_site_keeps_missing_and_empty_sitemap_warning(self) -> None:
        sitemap = self.fixture / "sitemap.xml"
        for state in ("missing", "empty"):
            with self.subTest(state=state):
                if sitemap.exists():
                    sitemap.unlink()
                if state == "empty":
                    sitemap.write_text(
                        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"></urlset>',
                        encoding="utf-8",
                    )
                result = subprocess.run(
                    [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
                    cwd=self.fixture,
                    env=self._environment(),
                    capture_output=True,
                    text=True,
                    check=False,
                )

                self.assertIn(
                    "WARN: sitemap.xml not found or empty.",
                    result.stdout + result.stderr,
                )

    def test_validate_site_does_not_label_unreadable_sitemap_empty(self) -> None:
        sitemap = self.fixture / "sitemap.xml"
        sitemap.unlink()
        sitemap.mkdir()
        result = subprocess.run(
            [sys.executable, str(self.fixture / "scripts" / "validate-site.py")],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        output = result.stdout + result.stderr
        self.assertEqual(1, result.returncode, output)
        self.assertIn(f"{sitemap}: sitemap could not be read:", output)
        self.assertNotIn("WARN: sitemap.xml not found or empty.", output)
        self.assertNotIn("Traceback", output)

    def test_locale_checker_reports_all_incomplete_locale_declarations(self) -> None:
        manifest = self.fixture / "locale-manifest.json"
        manifest.write_text(
            json.dumps(
                {
                    "target_locales": ["fr", "es"],
                    "locales": {
                        "fr": {"pages": []},
                        "es": {"status": "published"},
                    },
                }
            ),
            encoding="utf-8",
        )

        result = subprocess.run(
            [
                sys.executable,
                str(self.fixture / "scripts" / "check-locale-links.py"),
                "--manifest",
                str(manifest),
                "--sitemap",
                str(self.fixture / "locale-sitemap.xml"),
                "--search-index",
                str(self.fixture / "search-index.fr.json"),
            ],
            cwd=self.fixture,
            env=self._environment(),
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(1, result.returncode, result.stdout + result.stderr)
        self.assertEqual("", result.stdout)
        self.assertIn("Locale link check failed:\n", result.stderr)
        self.assertIn("manifest locale 'fr' pages must be a non-empty list", result.stderr)
        self.assertIn("manifest locale 'es' pages must be a non-empty list", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


class ReleasePackageIntegrityTests(unittest.TestCase):
    def test_verify_rejects_html_and_runtime_asset_changes_after_manifest(self) -> None:
        with tempfile.TemporaryDirectory(prefix="release-integrity-") as temporary:
            root = Path(temporary)
            source = root / "source"
            output = root / "release"
            (source / "config").mkdir(parents=True)
            (source / "site-src").mkdir()
            (source / "assets" / "data").mkdir(parents=True)
            (source / "assets" / "js").mkdir(parents=True)

            (source / "site-src" / "pages.json").write_text(
                json.dumps({"pages": [{"path": "index.html"}]}),
                encoding="utf-8",
            )
            (source / "config" / "murderbird-source-archive.json").write_text(
                json.dumps({
                    "schema": 1,
                    "excludedLibraryPngs": ["assets/img/library/archived.png"],
                }),
                encoding="utf-8",
            )
            root_files = {
                ".nojekyll": "",
                "CNAME": "overkillhill.com\n",
                "feed.xml": "<rss></rss>\n",
                "favicon.ico": "fixture icon\n",
                "favicon.svg": "<svg></svg>\n",
                "humans.txt": "Fixture\n",
                "llms.txt": "Fixture\n",
                "robots.txt": "User-agent: *\n",
                "site.webmanifest": "{}\n",
                "sitemap.xml": (
                    '<?xml version="1.0" encoding="UTF-8"?>\n'
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                    "<url><loc>https://overkillhill.com/</loc></url>"
                    "</urlset>\n"
                ),
                "index.html": "<!doctype html><title>Fixture</title>\n",
            }
            for relative, contents in root_files.items():
                target = source / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(contents, encoding="utf-8")
            (source / "assets" / "data" / "search-index.json").write_text(
                '{"entries":[]}\n',
                encoding="utf-8",
            )
            (source / "assets" / "js" / "app.js").write_text(
                "console.log('release fixture');\n",
                encoding="utf-8",
            )

            commit = "a" * 40
            script = ROOT / "scripts" / "build-release.py"

            def run_release(*, verify: bool) -> subprocess.CompletedProcess[str]:
                command = [
                    sys.executable,
                    str(script),
                    "--source",
                    str(source),
                    "--output",
                    str(output),
                    "--commit",
                    commit,
                ]
                if verify:
                    command.append("--verify")
                return subprocess.run(
                    command,
                    cwd=ROOT,
                    capture_output=True,
                    text=True,
                    check=False,
                )

            built = run_release(verify=False)
            self.assertEqual(0, built.returncode, built.stdout + built.stderr)
            verified = run_release(verify=True)
            self.assertEqual(0, verified.returncode, verified.stdout + verified.stderr)
            self.assertIn("Verified SHA-bound release:", verified.stdout)

            page = output / "index.html"
            original_page = page.read_bytes()
            page.write_bytes(original_page.replace(b"Fixture", b"Changed"))
            changed_page = run_release(verify=True)
            self.assertEqual(1, changed_page.returncode, changed_page.stdout + changed_page.stderr)
            self.assertIn("release manifest hash mismatch for index.html", changed_page.stderr)
            page.write_bytes(original_page)

            runtime_asset = output / "assets" / "js" / "app.js"
            original_runtime_asset = runtime_asset.read_bytes()
            runtime_asset.write_bytes(original_runtime_asset.replace(b"fixture", b"mutated"))
            changed_asset = run_release(verify=True)
            self.assertEqual(1, changed_asset.returncode, changed_asset.stdout + changed_asset.stderr)
            self.assertIn(
                "release manifest hash mismatch for assets/js/app.js",
                changed_asset.stderr,
            )


if __name__ == "__main__":
    unittest.main(verbosity=2)

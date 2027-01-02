#!/usr/bin/env python3
"""Regression coverage for CSP public-page discovery."""

from __future__ import annotations

import importlib.util
import unittest
import json
import io
import shutil
import subprocess
import tempfile
import sys
from contextlib import redirect_stderr, redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
CSP_PATH = ROOT / "scripts" / "csp.py"

spec = importlib.util.spec_from_file_location("csp", CSP_PATH)
if spec is None or spec.loader is None:
    raise RuntimeError("could not load scripts/csp.py")
csp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(csp)


class CspPageDiscoveryTests(unittest.TestCase):
    def assert_manifest_route_error(self, page: dict, expected: str) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            manifest = root / "site-src" / "pages.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({"pages": [page]}), encoding="utf-8")
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ):
                with self.assertRaisesRegex(csp.CspPageManifestError, expected):
                    csp.all_pages()

    def test_declared_untracked_route_participates_before_git_add(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "site-src").mkdir()
            (root / "tests" / "fixtures").mkdir(parents=True)
            (root / "i18n" / "pilot" / "es-mx" / "reviewed").mkdir(parents=True)
            (root / "new-story.html").write_text("<main>Story</main>", encoding="utf-8")
            (root / "tests" / "fixtures" / "declared.html").write_text(
                "<main>Fixture</main>", encoding="utf-8"
            )
            (root / "i18n" / "pilot" / "es-mx" / "reviewed" / "declared.html").write_text(
                "<main>Translation evidence</main>", encoding="utf-8"
            )
            (root / "site-src" / "pages.json").write_text(
                json.dumps(
                    {
                        "pages": [
                            {"path": "new-story.html"},
                            {"path": "tests/fixtures/declared.html"},
                            {"path": "i18n/pilot/es-mx/reviewed/declared.html"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ):
                pages = {p.relative_to(root).as_posix() for p in csp.all_pages()}
            self.assertEqual(pages, {"index.html", "new-story.html"})

    def test_missing_manifest_fails_instead_of_falling_back_to_tracked_pages(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "site-src").mkdir()
            (root / "index.html").write_text("<main>Tracked</main>", encoding="utf-8")
            (root / "new-story.html").write_text("<main>Untracked route</main>", encoding="utf-8")
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ):
                with self.assertRaises(csp.CspPageManifestError) as raised:
                    csp.all_pages()
            self.assertEqual(
                str(raised.exception),
                "site-src/pages.json: required CSP source page manifest is missing or not a regular file. "
                "Restore site-src/pages.json or regenerate the source page inventory "
                "before running CSP generation.",
            )

    def test_invalid_manifest_route_fails_with_actionable_error(self) -> None:
        self.assert_manifest_route_error(
            {}, r'pages\.json: page entry 1 path <missing> must contain a non-empty string "path"'
        )
        self.assert_manifest_route_error(
            {"path": "new-story.txt"},
            r'new-story\.txt.*normalized repository-relative \.html path',
        )

    def test_missing_manifest_route_fails_with_actionable_error(self) -> None:
        self.assert_manifest_route_error(
            {"path": "new-story.html"},
            r"new-story\.html.*does not exist as a regular HTML file; generate the page",
        )

    def test_empty_manifest_fails_with_actionable_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            manifest = root / "site-src" / "pages.json"
            manifest.parent.mkdir(parents=True)
            manifest.write_text(json.dumps({"pages": []}), encoding="utf-8")
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ):
                with self.assertRaisesRegex(
                    csp.CspPageManifestError,
                    r'pages\.json: "pages" must not be empty.*Regenerate the source page inventory',
                ):
                    csp.all_pages()

    def test_duplicate_public_manifest_route_fails_with_actionable_error(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            manifest = root / "site-src" / "pages.json"
            manifest.parent.mkdir(parents=True)
            (root / "new-story.html").write_text("<main>Story</main>", encoding="utf-8")
            manifest.write_text(
                json.dumps(
                    {
                        "pages": [
                            {"path": "new-story.html"},
                            {"path": "new-story.html"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ):
                with self.assertRaisesRegex(
                    csp.CspPageManifestError,
                    r"duplicate public route 'new-story\.html' in page entries 1 and 2",
                ):
                    csp.all_pages()

    def test_outside_root_manifest_route_fails_with_actionable_error(self) -> None:
        self.assert_manifest_route_error(
            {"path": "../outside.html"},
            r"outside\.html.*outside or could escape the repository root",
        )

    def test_generate_csp_prints_manifest_errors_without_a_traceback(self) -> None:
        generator_path = ROOT / "scripts" / "generate-csp.py"
        generator_spec = importlib.util.spec_from_file_location(
            "test_generate_csp", generator_path
        )
        if generator_spec is None or generator_spec.loader is None:
            self.fail("could not load scripts/generate-csp.py")
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)
        message = (
            "site-src/pages.json: required CSP source page manifest is missing or not a "
            "regular file. Restore site-src/pages.json or regenerate the source page "
            "inventory before running CSP generation."
        )
        with patch.object(
            generator,
            "all_pages",
            side_effect=generator.CspPageManifestError(message),
        ), patch.object(generator, "build_policies") as build_policies:
            output = io.StringIO()
            with redirect_stderr(output):
                result = generator.main(["--check"])
        self.assertEqual(result, 1)
        self.assertEqual(output.getvalue().strip(), f"CSP page manifest error: {message}")
        build_policies.assert_not_called()

    def test_generation_rejects_invalid_headers_before_changing_generated_files(self) -> None:
        generator_path = ROOT / "scripts" / "generate-csp.py"
        generator_spec = importlib.util.spec_from_file_location(
            "test_generate_csp_header_preflight", generator_path
        )
        if generator_spec is None or generator_spec.loader is None:
            self.fail("could not load scripts/generate-csp.py")
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)

        cases = (
            ("missing", None, "_headers is missing"),
            (
                "ambiguous",
                (
                    "/**\n"
                    "  Content-Security-Policy: default-src 'self'\n"
                    "  Content-Security-Policy: script-src 'self'\n"
                ),
                "_headers: expected one enforcing CSP header and no report-only CSP header",
            ),
        )
        for label, header_text, expected_message in cases:
            with self.subTest(header_state=label), tempfile.TemporaryDirectory() as directory:
                root = Path(directory).resolve()
                headers = root / "_headers"
                if header_text is not None:
                    headers.write_text(header_text, encoding="utf-8")
                policy_file = root / "config" / "csp-policies.json"
                policy_file.parent.mkdir(parents=True)
                original_policy = "{\n  \"preserved\": true\n}\n"
                policy_file.write_text(original_policy, encoding="utf-8")
                page = root / "index.html"
                original_page = '<meta http-equiv="Content-Security-Policy" content="old">\n'
                page.write_text(original_page, encoding="utf-8")
                output = io.StringIO()
                with patch.object(generator, "ROOT", root), patch.object(
                    generator, "POLICY_FILE", policy_file
                ), patch.object(generator, "all_pages", return_value=[page]), patch.object(
                    generator, "build_policies", return_value={"standard": "default-src 'self'"}
                ), patch.object(generator, "page_class", return_value="standard"), patch.object(
                    generator, "render_meta", return_value='<meta http-equiv="Content-Security-Policy" content="new">'
                ), redirect_stdout(output):
                    result = generator.main([])

                self.assertEqual(1, result, output.getvalue())
                self.assertIn(expected_message, output.getvalue())
                self.assertEqual(original_policy, policy_file.read_text(encoding="utf-8"))
                self.assertEqual(original_page, page.read_text(encoding="utf-8"))
                if header_text is None:
                    self.assertFalse(headers.exists())
                else:
                    self.assertEqual(header_text, headers.read_text(encoding="utf-8"))

    def test_generate_csp_names_unreadable_page_without_traceback(self) -> None:
        generator_path = ROOT / "scripts" / "generate-csp.py"
        generator_spec = importlib.util.spec_from_file_location(
            "test_generate_csp_unreadable_page", generator_path
        )
        if generator_spec is None or generator_spec.loader is None:
            self.fail("could not load scripts/generate-csp.py")
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)
        runtime_csp = __import__("csp")

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            page = root / "index.html"
            original_page = '<meta http-equiv="Content-Security-Policy" content="old">\n'
            page.write_text(original_page, encoding="utf-8")
            headers = root / "_headers"
            original_headers = "/**\n  Content-Security-Policy: default-src 'self'\n"
            headers.write_text(original_headers, encoding="utf-8")
            policy_file = root / "config" / "csp-policies.json"
            policy_file.parent.mkdir(parents=True)
            original_policy = '{"preserved": true}\n'
            policy_file.write_text(original_policy, encoding="utf-8")
            original_read_text = Path.read_text

            def deny_page_read(path, *args, **kwargs):
                if path == page:
                    raise PermissionError("fixture read denied")
                return original_read_text(path, *args, **kwargs)

            output = io.StringIO()
            with patch.object(generator, "ROOT", root), patch.object(
                generator, "POLICY_FILE", policy_file
            ), patch.object(generator, "all_pages", return_value=[page]), patch.object(
                runtime_csp, "ROOT", root
            ), patch.object(runtime_csp, "all_pages", return_value=[page]), patch.object(
                Path, "read_text", autospec=True, side_effect=deny_page_read
            ), redirect_stderr(output):
                result = generator.main([])

            message = output.getvalue()
            self.assertEqual(1, result)
            self.assertIn("CSP page read error:", message)
            self.assertIn(str(page), message)
            self.assertNotIn("Traceback", message)
            self.assertEqual(original_policy, policy_file.read_text(encoding="utf-8"))
            self.assertEqual(original_headers, headers.read_text(encoding="utf-8"))
            self.assertEqual(original_page, page.read_text(encoding="utf-8"))

    def test_generate_csp_names_page_write_failures_without_false_success(self) -> None:
        generator_path = ROOT / "scripts" / "generate-csp.py"
        generator_spec = importlib.util.spec_from_file_location(
            "test_generate_csp_unwritable_page", generator_path
        )
        if generator_spec is None or generator_spec.loader is None:
            self.fail("could not load scripts/generate-csp.py")
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            page = root / "index.html"
            original_page = '<meta http-equiv="Content-Security-Policy" content="old">\n'
            page.write_text(original_page, encoding="utf-8")
            headers = root / "_headers"
            headers.write_text(
                "/**\n  Content-Security-Policy: default-src 'self'\n",
                encoding="utf-8",
            )
            policy_file = root / "config" / "csp-policies.json"
            policy_file.parent.mkdir(parents=True)
            policy_file.write_text('{"preserved": true}\n', encoding="utf-8")
            original_write_text = Path.write_text

            def deny_page_write(path, *args, **kwargs):
                if path == page:
                    raise PermissionError("fixture write denied")
                return original_write_text(path, *args, **kwargs)

            output = io.StringIO()
            with patch.object(generator, "ROOT", root), patch.object(
                generator, "POLICY_FILE", policy_file
            ), patch.object(generator, "all_pages", return_value=[page]), patch.object(
                generator, "build_policies", return_value={"standard": "default-src 'self'"}
            ), patch.object(generator, "page_class", return_value="standard"), patch.object(
                generator,
                "render_meta",
                return_value='<meta http-equiv="Content-Security-Policy" content="new">',
            ), patch.object(
                Path, "write_text", autospec=True, side_effect=deny_page_write
            ), redirect_stdout(output):
                result = generator.main([])

            message = output.getvalue()
            self.assertEqual(1, result)
            self.assertIn(str(page), message)
            self.assertIn("could not write CSP page", message)
            self.assertNotIn("Traceback", message)
            self.assertEqual(original_page, page.read_text(encoding="utf-8"))

    def test_generate_csp_outside_git_worktree_prints_inventory_error_without_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            scripts = root / "scripts"
            scripts.mkdir()
            for filename in ("generate-csp.py", "csp.py", "public_page_boundary.py"):
                shutil.copy2(ROOT / "scripts" / filename, scripts / filename)

            result = subprocess.run(
                [sys.executable, str(scripts / "generate-csp.py")],
                cwd=root,
                capture_output=True,
                text=True,
                check=False,
            )

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("CSP page inventory error:", result.stderr)
        self.assertIn("requires a Git worktree", result.stderr)
        self.assertIn("Run the release validator from the repository checkout", result.stderr)
        self.assertNotIn("Traceback", result.stderr)

    def test_check_reports_all_broken_page_declarations_at_once(self) -> None:
        generator_path = ROOT / "scripts" / "generate-csp.py"
        generator_spec = importlib.util.spec_from_file_location(
            "test_generate_csp_all_manifest_errors", generator_path
        )
        if generator_spec is None or generator_spec.loader is None:
            self.fail("could not load scripts/generate-csp.py")
        generator = importlib.util.module_from_spec(generator_spec)
        generator_spec.loader.exec_module(generator)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            site_src = root / "site-src"
            site_src.mkdir()
            evidence = root / "tests" / "fixtures" / "evidence.html"
            evidence.parent.mkdir(parents=True)
            evidence.write_text("<main>Reviewed evidence</main>", encoding="utf-8")
            valid_route = root / "valid.html"
            valid_route.write_text("<main>Valid</main>", encoding="utf-8")
            (site_src / "pages.json").write_text(
                json.dumps(
                    {
                        "pages": [
                            None,
                            {},
                            {"path": "../outside.html"},
                            {"path": "stale.html"},
                            {"path": "nested//bad.html"},
                            {"path": "tests/fixtures/evidence.html"},
                            {"path": "valid.html"},
                        ]
                    }
                ),
                encoding="utf-8",
            )
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="index.html\n")
            ), patch.object(generator, "all_pages", csp.all_pages), patch.object(
                generator, "CspPageManifestError", csp.CspPageManifestError
            ):
                output = io.StringIO()
                with redirect_stderr(output):
                    result = generator.main(["--check"])

        self.assertEqual(result, 1)
        message = output.getvalue()
        self.assertIn("CSP page manifest error:", message)
        self.assertIn('page entry 1 path <unavailable> must be an object with a "path"', message)
        self.assertIn('page entry 2 path <missing> must contain a non-empty string "path"', message)
        self.assertIn("page entry 3 path '../outside.html' is outside or could escape", message)
        self.assertIn(
            "page entry 4 path 'stale.html' does not exist as a regular HTML file", message
        )
        self.assertIn(
            "page entry 5 path 'nested//bad.html' must be a normalized repository-relative",
            message,
        )
        self.assertNotIn("tests/fixtures/evidence.html", message)
        self.assertNotIn("valid.html", message)

    def test_test_fixtures_are_not_public_csp_pages(self) -> None:
        pages = {page.relative_to(ROOT).as_posix() for page in csp.all_pages()}

        self.assertIn("index.html", pages)
        self.assertFalse(any(page.startswith("tests/fixtures/") for page in pages))
        self.assertFalse(any(page.startswith("i18n/") for page in pages))

    def test_translation_evidence_is_not_a_live_asset_consumer(self) -> None:
        # Saved reviews retain their original hashes; actual locale routes must
        # still participate in every live-page and asset-fingerprint check.
        modules = []
        original_path = sys.path[:]
        try:
            sys.path.insert(0, str(ROOT / "scripts"))
            for filename in ("validate-site.py", "cache-bust.py"):
                module_spec = importlib.util.spec_from_file_location(filename[:-3], ROOT / "scripts" / filename)
                if module_spec is None or module_spec.loader is None:
                    raise RuntimeError(f"could not load scripts/{filename}")
                module = importlib.util.module_from_spec(module_spec)
                module_spec.loader.exec_module(module)
                modules.append(module)
        finally:
            sys.path[:] = original_path
        validator, cache = modules
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            names = {"index.html", "es-mx/index.html", "fr/about/index.html",
                     "i18n/pilot/es-mx/reviewed/index.html"}
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("<main>Example</main>", encoding="utf-8")
            source_manifest = root / "site-src" / "pages.json"
            source_manifest.parent.mkdir(parents=True)
            source_manifest.write_text(
                json.dumps({"pages": [{"path": name} for name in sorted(names)]}),
                encoding="utf-8",
            )
            expected = names - {"i18n/pilot/es-mx/reviewed/index.html"}
            with patch.object(csp, "ROOT", root), patch.object(
                csp.subprocess, "run", return_value=SimpleNamespace(stdout="\n".join(names))
            ), patch.object(validator, "ROOT", root):
                self.assertEqual({p.relative_to(root).as_posix() for p in csp.all_pages()}, expected)
                self.assertEqual({p.relative_to(root).as_posix() for p in validator.find_html_files()}, expected)
                self.assertEqual({p.relative_to(root).as_posix() for p in cache.iter_html_files(root)}, expected)


class CspStructuredDataTests(unittest.TestCase):
    def test_json_ld_is_not_hashed_but_everything_that_runs_is(self) -> None:
        data = '<script type="application/ld+json">{"@type": "Article"}</script>'
        runs = (
            "<script>one()</script>",
            '<script type="module">two()</script>',
            '<script type="speculationrules">{"prefetch": []}</script>',
            # An unknown type stays hashed, so a typo cannot hide a script.
            '<script type="application/ld+jsonx">three()</script>',
            '<script data-type="application/ld+json">four()</script>',
            '<script type="module" type="application/ld+json">five()</script>',
        )
        self.assertEqual(csp.inline_script_hashes(data), set())
        self.assertEqual(len(csp.inline_script_hashes(data + "".join(runs))), len(runs))

    def test_changing_structured_data_leaves_every_policy_alone(self) -> None:
        page = ROOT / "manifesto/index.html"
        before = csp.build_policies()
        original = csp.read_page_source

        def edited(path: Path) -> str:
            source = original(path)
            return source.replace('"@context"', '"edited": true, "@context"') if path == page else source

        self.assertNotEqual(edited(page), original(page))
        with patch.object(csp, "read_page_source", edited):
            self.assertEqual(csp.build_policies(), before)


class CspMurderbirdMediaTests(unittest.TestCase):
    def test_song_allowance_is_limited_to_murderbird_routes(self) -> None:
        self.assertEqual(csp.page_class(ROOT / "writings/murderbird/index.html"), "murderbird")
        self.assertEqual(csp.page_class(ROOT / "projects/murderbird-uncaged/index.html"), "murderbird")
        self.assertEqual(csp.page_class(ROOT / "writings/index.html"), "standard")
        self.assertEqual(csp.page_class(ROOT / "fr/index.html"), "standard")

    def test_only_murderbird_policy_allows_the_exact_published_song(self) -> None:
        policies = csp.build_policies()
        for kind, policy in policies.items():
            directives = dict(part.strip().split(" ", 1) for part in policy.split(";") if " " in part.strip())
            if kind == "murderbird":
                self.assertEqual(directives["media-src"], "'self' " + csp.MURDERBIRD_THEME_AUDIO)
                self.assertNotIn("'unsafe-inline'", directives["style-src"])
                self.assertNotIn("'unsafe-inline'", directives["script-src"])
            else:
                self.assertNotIn("media-src", directives)
                self.assertEqual(directives["default-src"], "'self'")

    def test_header_allows_the_song_without_allowing_the_whole_host(self) -> None:
        directives = dict(part.strip().split(" ", 1) for part in csp.build_edge_policy().split(";") if " " in part.strip())
        self.assertEqual(directives["media-src"], "'self' " + csp.MURDERBIRD_THEME_AUDIO)


if __name__ == "__main__":
    unittest.main(verbosity=2)

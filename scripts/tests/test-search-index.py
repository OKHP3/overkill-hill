#!/usr/bin/env python3
"""Regression tests for read-only search-index freshness checks."""

from __future__ import annotations

import copy
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from contextlib import contextmanager, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts" / "build-search-index.py"
SPEC = importlib.util.spec_from_file_location("build_search_index", BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("could not load scripts/build-search-index.py")
builder = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = builder
SPEC.loader.exec_module(builder)


class SearchIndexCheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.index_path = self.root / "assets" / "data" / "search-index.json"
        self.index_path.parent.mkdir(parents=True)
        self.report_path = self.root / "freshness-report.json"
        self.payload = {
            "site": "https://example.test",
            "generated": "static",
            "count": 1,
            "entries": [{"url": "/about/", "title": "About", "category": "Brand"}],
        }

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def run_check(self, *, unreadable: bool = False):
        stdout = io.StringIO()
        stderr = io.StringIO()
        args = ["--check", "--report", str(self.report_path)]
        with (
            patch.object(builder, "ROOT", self.root),
            patch.object(builder, "build_payload", return_value=self.payload),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            if unreadable:
                original_read_text = Path.read_text

                def fail_index_read(path, *args, **kwargs):
                    if path == self.index_path:
                        raise PermissionError("permission denied")
                    return original_read_text(path, *args, **kwargs)

                with patch.object(Path, "read_text", fail_index_read):
                    result = builder.main(args)
            else:
                result = builder.main(args)
        report = json.loads(self.report_path.read_text(encoding="utf-8"))
        return result, stdout.getvalue(), stderr.getvalue(), report

    def test_malformed_json_reports_input_problem_without_routes_or_rewrite(self) -> None:
        original = b'{"entries": [broken'
        self.index_path.write_bytes(original)

        result, _, stderr, report = self.run_check()

        self.assertEqual(result, 1)
        self.assertIn("Search index is malformed", stderr)
        self.assertIn("invalid JSON", stderr)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["inputProblem"]["kind"], "invalid_json")
        self.assertEqual(report["affectedRoutes"], [])
        self.assertEqual(self.index_path.read_bytes(), original)

    def test_missing_index_reports_missing_input_without_routes(self) -> None:
        result, _, stderr, report = self.run_check()

        self.assertEqual(result, 1)
        self.assertIn("Search index is missing", stderr)
        self.assertEqual(report["inputProblem"]["kind"], "missing")
        self.assertEqual(report["affectedRoutes"], [])
        self.assertFalse(self.index_path.exists())

    def test_unreadable_index_reports_read_error_without_routes_or_rewrite(self) -> None:
        original = b"committed bytes"
        self.index_path.write_bytes(original)

        result, _, stderr, report = self.run_check(unreadable=True)

        self.assertEqual(result, 1)
        self.assertIn("Search index is unreadable", stderr)
        self.assertEqual(report["inputProblem"]["kind"], "unreadable")
        self.assertEqual(report["affectedRoutes"], [])
        self.assertEqual(self.index_path.read_bytes(), original)

    def test_valid_stale_report_identifies_the_changed_route(self) -> None:
        committed = copy.deepcopy(self.payload)
        committed["entries"][0]["title"] = "Old title"
        original = json.dumps(committed, ensure_ascii=False, indent=2).encode("utf-8")
        self.index_path.write_bytes(original)

        result, _, stderr, report = self.run_check()

        self.assertEqual(result, 1)
        self.assertIn("Search index is stale", stderr)
        self.assertIsNone(report["inputProblem"])
        self.assertEqual(report["affectedRoutes"], ["/about/"])
        self.assertEqual(self.index_path.read_bytes(), original)

    def test_current_report_has_no_input_problem_or_affected_routes(self) -> None:
        original = json.dumps(
            self.payload, ensure_ascii=False, indent=2
        ).encode("utf-8")
        self.index_path.write_bytes(original)

        result, stdout, _, report = self.run_check()

        self.assertEqual(result, 0)
        self.assertIn("Search index is current", stdout)
        self.assertEqual(report["status"], "current")
        self.assertIsNone(report["inputProblem"])
        self.assertEqual(report["affectedRoutes"], [])
        self.assertEqual(self.index_path.read_bytes(), original)

    def test_failed_report_replacement_preserves_report_and_finding(self) -> None:
        stale = copy.deepcopy(self.payload)
        stale["entries"][0]["title"] = "Old title"
        previous_report = {"status": "previous-complete"}
        previous_bytes = json.dumps(previous_report).encode("utf-8")
        cases = (
            (json.dumps(stale).encode("utf-8"), "Search index is stale"),
            (b'{"entries": [broken', "Search index is malformed"),
        )
        for index_bytes, finding in cases:
            with self.subTest(finding=finding):
                self.index_path.write_bytes(index_bytes)
                self.report_path.write_bytes(previous_bytes)
                with patch.object(builder.os, "replace", side_effect=PermissionError("replacement blocked")):
                    result, _, stderr, report = self.run_check()

                self.assertEqual(result, 1)
                self.assertIn(finding, stderr)
                self.assertIn("replacement blocked", stderr)
                self.assertIn("No new report was written.", stderr)
                self.assertEqual(report, previous_report)
                self.assertEqual(self.report_path.read_bytes(), previous_bytes)
                self.assertEqual(list(self.root.glob(f".{self.report_path.name}.*.tmp")), [])

    def test_partial_report_write_keeps_previous_bytes_and_index_finding(self) -> None:
        previous = b'{ "status": "previous-complete" }\n'
        self.report_path.write_bytes(previous)
        self.index_path.write_bytes(b'{"entries": [broken')
        create_temporary = tempfile.NamedTemporaryFile

        @contextmanager
        def interrupted_temporary(*args, **kwargs):
            with create_temporary(*args, **kwargs) as temporary:
                write = temporary.write

                def partial_write(content):
                    write(content[:8])
                    temporary.flush()
                    raise OSError("interrupted during report write")

                with patch.object(temporary, "write", side_effect=partial_write):
                    yield temporary

        with patch.object(builder.tempfile, "NamedTemporaryFile", interrupted_temporary):
            result, _, stderr, _ = self.run_check()

        self.assertEqual(result, 1)
        self.assertIn("Search index is malformed", stderr)
        self.assertIn("interrupted during report write", stderr)
        self.assertEqual(self.report_path.read_bytes(), previous)
        self.assertEqual(list(self.root.glob(f".{self.report_path.name}.*.tmp")), [])

    def test_duplicate_route_cannot_hide_a_stale_entry(self) -> None:
        committed = copy.deepcopy(self.payload)
        stale = copy.deepcopy(committed["entries"][0])
        stale["title"] = "Old title"
        committed["entries"].insert(0, stale)
        original = json.dumps(committed, ensure_ascii=False, indent=2).encode("utf-8")
        self.index_path.write_bytes(original)

        result, _, stderr, report = self.run_check()

        self.assertEqual(result, 1)
        self.assertEqual(report["status"], "error")
        self.assertEqual(report["inputProblem"]["kind"], "invalid_structure")
        self.assertIn("duplicate", stderr)
        self.assertIn("/about/", stderr)
        self.assertEqual(self.index_path.read_bytes(), original)

    def test_invalid_index_structures_report_input_problem_without_routes_or_rewrite(self) -> None:
        cases = (
            ("non-object root", [], "expected a JSON object"),
            ("missing entries", {"site": "https://example.test"}, "expected an 'entries' array"),
            ("non-array entries", {"entries": {}}, "expected an 'entries' array"),
            (
                "entry without string URL",
                {"entries": [{"url": 17}]},
                "entry 1 must be an object with a string 'url'",
            ),
        )

        for label, committed, expected_problem in cases:
            with self.subTest(label=label):
                original = (
                    json.dumps(committed, ensure_ascii=False, indent=2) + "\n"
                ).encode("utf-8")
                self.index_path.write_bytes(original)

                result, _, stderr, report = self.run_check()

                self.assertEqual(result, 1)
                self.assertIn("Search index is malformed", stderr)
                self.assertIn(expected_problem, stderr)
                self.assertEqual(report["status"], "error")
                self.assertEqual(report["inputProblem"]["kind"], "invalid_structure")
                self.assertIn(expected_problem, report["inputProblem"]["message"])
                self.assertEqual(report["affectedRoutes"], [])
                self.assertEqual(self.index_path.read_bytes(), original)

    def test_unwritable_report_fails_without_claiming_success_or_rewriting_index(self) -> None:
        original = (
            json.dumps(self.payload, ensure_ascii=False, indent=2) + "\n"
        ).encode("utf-8")
        self.index_path.write_bytes(original)
        blocked_parent = self.root / "not-a-directory"
        blocked_parent.write_text("blocking report directory", encoding="utf-8")
        report_path = blocked_parent / "freshness-report.json"
        stdout = io.StringIO()
        stderr = io.StringIO()

        with (
            patch.object(builder, "ROOT", self.root),
            patch.object(builder, "build_payload", return_value=self.payload),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            result = builder.main(["--check", "--report", str(report_path)])

        self.assertEqual(result, 1)
        self.assertIn("Could not write search-index report", stderr.getvalue())
        self.assertIn(str(report_path), stderr.getvalue())
        self.assertEqual(stdout.getvalue(), "")
        self.assertFalse(report_path.exists())
        self.assertEqual(self.index_path.read_bytes(), original)


if __name__ == "__main__":
    unittest.main(verbosity=2)

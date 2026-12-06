#!/usr/bin/env python3
"""Exercise the Pages freshness dependency and its actual command in copied sites."""

import hashlib
import json
import re
import shlex
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
COMMAND = "python3 scripts/check-i18n-release.py --mode check --format json"


def job_block(workflow, name):
    """Select a top-level job in the repository's block-style workflows."""
    match = re.search(rf"^  {re.escape(name)}:\n(.*?)(?=^  \S|\Z)", workflow, re.M | re.S)
    if match is None:
        raise AssertionError(f"Missing workflow job: {name}")
    return match.group(1)


def gate_command():
    workflow = (ROOT / ".github/workflows/validate.yml").read_text()
    validation = job_block(workflow, "validate")
    steps = re.split(r"^      - name: ", validation, flags=re.M)[1:]
    gates = [step for step in steps if f"        run: {COMMAND}\n" in step]
    if len(gates) != 1:
        raise AssertionError("Reusable validation must run exactly one live i18n check")
    gate = gates[0]
    if re.search(r"^        (if|continue-on-error|working-directory|shell):", gate, re.M):
        raise AssertionError("The freshness gate must use the default blocking execution")
    return gate.split("        run: ", 1)[1].splitlines()[0]


class I18nWorkflowTests(unittest.TestCase):
    def test_pages_requires_validation_and_gate_precedes_release_artifact(self):
        pages = (ROOT / ".github/workflows/pages.yml").read_text()
        workflow = (ROOT / ".github/workflows/validate.yml").read_text()
        self.assertRegex(workflow, r"(?m)^  workflow_call:")
        self.assertRegex(job_block(pages, "validate"),
                         r"(?m)^    uses: \./\.github/workflows/validate.yml$")
        self.assertNotRegex(job_block(pages, "validate"),
                            r"(?m)^    (if|continue-on-error):")
        deploy = job_block(pages, "deploy")
        self.assertRegex(deploy, r"(?m)^    needs: validate$")
        self.assertNotRegex(deploy, r"(?m)^    (if|continue-on-error):")
        validation = job_block(workflow, "validate")
        self.assertRegex(validation, r"(?m)^    if: github.event_name != 'schedule'$")
        self.assertNotRegex(validation, r"(?m)^    continue-on-error:")
        command = gate_command()
        self.assertLess(validation.index(command), validation.index("--output site-release"))
        self.assertLess(validation.index(command), validation.index("path: site-release"))
        self.assertIn("run: python3 tests/test-i18n-workflow.py", validation)

    def run_copied_site(
        self,
        stale_locales=(),
        mutate_target=None,
        mutate_targets=(),
        change_target_line_endings=None,
        change_target_lone_cr=None,
        change_source_line_endings=None,
        blocking_locales=None,
        align_ledger_to_copied_pages=False,
    ):
        # Copy only the detector's real inputs. No source, review, or ledger writes
        # reach the checkout, and the wrapper runs without mocks.
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config = json.loads((ROOT / "i18n/sync.config.json").read_text())
            paths = {
                "scripts/check-i18n-release.py",
                ".agents/skills/okhp3-i18n-page-sync/scripts/i18n-page-sync.py",
                "i18n/sync.config.json", config["state_file"], config["search_index"],
            }
            review_files = set(
                config.get("advisory_coverage_review_records", {}).values()
            )
            paths.update(review_files)
            for route in config["in_scope_routes"]:
                page = (route.strip("/") + "/index.html").lstrip("/")
                paths.add(page)
                for locale in config["target_locales"].values():
                    paths.add(f"{locale['root']}/{page}")
            for relative in paths:
                target = root / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / relative, target)
            for relative in review_files:
                self.assertTrue(
                    (root / relative).is_file(),
                    f"copied-site fixture omitted configured advisory review file: {relative}",
                )
            if blocking_locales is not None:
                config["blocking_locales"] = list(blocking_locales)
                (root / "i18n/sync.config.json").write_text(json.dumps(config))
            ledger = root / config["state_file"]
            state = json.loads(ledger.read_text())
            if align_ledger_to_copied_pages:
                for route in config["in_scope_routes"]:
                    source_relative = (
                        f"{route.strip('/')}/index.html"
                        if route.strip("/")
                        else "index.html"
                    )
                    source_path = root / source_relative
                    for locale, locale_config in config["target_locales"].items():
                        target_path = (
                            root
                            / locale_config["root"]
                            / source_relative
                        )
                        route_state = state.setdefault("pages", {}).setdefault(
                            route,
                            {"targets": {}},
                        )
                        target_state = route_state.setdefault("targets", {}).setdefault(
                            locale,
                            {},
                        )
                        target_state["synced_source_sha256"] = hashlib.sha256(
                            source_path.read_bytes().replace(b"\r\n", b"\n")
                        ).hexdigest()
                        target_state["target_sha256"] = hashlib.sha256(
                            target_path.read_bytes().replace(b"\r\n", b"\n")
                        ).hexdigest()
            for locale in stale_locales:
                state["pages"]["/about/"]["targets"][locale]["synced_source_sha256"] = "0" * 64
            if change_target_line_endings is not None:
                locale, route = change_target_line_endings
                page = (route.strip("/") + "/index.html").lstrip("/")
                target = root / f"{config['target_locales'][locale]['root']}/{page}"
                normalized = target.read_bytes().replace(b"\r\n", b"\n")
                state["pages"][route]["targets"][locale]["target_sha256"] = (
                    hashlib.sha256(normalized).hexdigest()
                )
            ledger.write_text(json.dumps(state))
            targets = list(mutate_targets)
            if mutate_target is not None:
                targets.append(mutate_target)
            for locale, route in targets:
                page = (route.strip("/") + "/index.html").lstrip("/")
                target = root / f"{config['target_locales'][locale]['root']}/{page}"
                target.write_bytes(target.read_bytes() + b"\n<!-- reviewed target drift -->\n")
            if change_source_line_endings is not None:
                route = change_source_line_endings
                page = (
                    (route.strip("/") + "/index.html")
                    if route.strip("/")
                    else "index.html"
                )
                source = root / page
                original = source.read_bytes()
                if b"\r\n" in original:
                    changed = original.replace(b"\r\n", b"\n")
                else:
                    changed = original.replace(b"\n", b"\r\n")
                self.assertNotEqual(original, changed)
                self.assertEqual(
                    original.replace(b"\r\n", b"\n"),
                    changed.replace(b"\r\n", b"\n"),
                )
                source.write_bytes(changed)
            if change_target_line_endings is not None:
                locale, route = change_target_line_endings
                page = (route.strip("/") + "/index.html").lstrip("/")
                target = root / f"{config['target_locales'][locale]['root']}/{page}"
                original = target.read_bytes()
                if b"\r\n" in original:
                    changed = original.replace(b"\r\n", b"\n")
                else:
                    changed = original.replace(b"\n", b"\r\n")
                self.assertNotEqual(original, changed)
                self.assertEqual(
                    original.replace(b"\r\n", b"\n"),
                    changed.replace(b"\r\n", b"\n"),
                )
                target.write_bytes(changed)
            if change_target_lone_cr is not None:
                locale, route = change_target_lone_cr
                page = (route.strip("/") + "/index.html").lstrip("/")
                target = root / f"{config['target_locales'][locale]['root']}/{page}"
                original = target.read_bytes()
                changed = original.replace(b"\r\n", b"\n").replace(b"\n", b"\r")
                self.assertNotEqual(original, changed)
                self.assertIn(b"\r", changed)
                self.assertNotIn(b"\n", changed)
                target.write_bytes(changed)
            ledger_before = ledger.read_bytes()
            before = {path: path.read_bytes() for path in root.rglob("*") if path.is_file()}
            result = subprocess.run(shlex.split(gate_command()), cwd=root,
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(ledger_before, ledger.read_bytes())
            self.assertEqual(before, {path: path.read_bytes() for path in root.rglob("*") if path.is_file()})
            self.assertIn(result.returncode, (0, 1), result.stderr)
            return result.returncode, json.loads(result.stdout)

    def test_current_reviewed_french_passes_actual_workflow_command(self):
        code, report = self.run_copied_site()
        self.assertEqual(0, code)
        self.assertEqual([], report["policy"]["blocking_items"])
        self.assertEqual(0, sum(item["locale"] == "fr" for item in report["policy"]["blocking_items"]))

    def test_stale_french_remains_advisory_actual_workflow_command(self):
        code, report = self.run_copied_site(("fr",))
        self.assertEqual(0, code)
        self.assertTrue(any(item["locale"] == "fr" and item["route"] == "/about/"
                            and item["status"] == "stale"
                            for item in report["policy"]["advisory_items"]))

    def test_reviewed_french_target_drift_blocks_actual_workflow_command_for_every_route(self):
        config = json.loads((ROOT / "i18n/sync.config.json").read_text())
        for route in config["in_scope_routes"]:
            with self.subTest(route=route):
                code, report = self.run_copied_site(
                    mutate_target=("fr", route),
                    blocking_locales=("fr",),
                )
                self.assertEqual(1, code)
                self.assertTrue(any(
                    item["locale"] == "fr"
                    and item["route"] == route
                    for item in report["target_changed"]
                ))
                self.assertTrue(any(
                    item["locale"] == "fr"
                    and item["route"] == route
                    and item["status"] == "target_changed"
                    for item in report["policy"]["blocking_items"]
                ))

    def test_french_line_ending_only_change_does_not_count_as_target_drift(self):
        code, report = self.run_copied_site(
            change_target_line_endings=("fr", "/about/"),
        )

        self.assertEqual(0, code)
        self.assertFalse(any(
            item["locale"] == "fr" and item["route"] == "/about/"
            for item in report["target_changed"]
        ))
        self.assertFalse(any(
            item["locale"] == "fr"
            and item["route"] == "/about/"
            and item["status"] == "target_changed"
            for item in report["policy"]["blocking_items"]
        ))

    def test_french_source_line_ending_only_change_does_not_mark_route_stale(self):
        route = "/about/"
        code, report = self.run_copied_site(
            change_source_line_endings=route,
            align_ledger_to_copied_pages=True,
        )

        self.assertEqual(0, code)
        policy_items = (
            report["policy"]["advisory_items"]
            + report["policy"]["blocking_items"]
        )
        self.assertFalse(any(
            item["locale"] == "fr"
            and item["route"] == route
            and item["status"] == "stale"
            for item in policy_items
        ))
        self.assertFalse(any(
            item["locale"] == "fr" and item["route"] == route
            for item in report["target_changed"]
        ))

    def test_lone_cr_in_reviewed_target_is_reported_as_target_changed(self):
        locale, route = "fr", "/about/"
        code, report = self.run_copied_site(
            change_target_lone_cr=(locale, route),
            blocking_locales=(locale,),
            align_ledger_to_copied_pages=True,
        )

        self.assertEqual(1, code)
        self.assertTrue(any(
            item["locale"] == locale and item["route"] == route
            for item in report["target_changed"]
        ))
        self.assertTrue(any(
            item["locale"] == locale
            and item["route"] == route
            and item["status"] == "target_changed"
            for item in report["policy"]["blocking_items"]
        ))

    def test_multiple_reviewed_french_target_changes_block_in_one_report(self):
        config = json.loads((ROOT / "i18n/sync.config.json").read_text())
        routes = config["in_scope_routes"]
        code, report = self.run_copied_site(
            mutate_targets=[("fr", route) for route in routes],
            blocking_locales=("fr",),
        )

        self.assertEqual(1, code)
        for route in routes:
            with self.subTest(route=route):
                self.assertTrue(any(
                    item["locale"] == "fr" and item["route"] == route
                    for item in report["target_changed"]
                ))
                self.assertTrue(any(
                    item["locale"] == "fr"
                    and item["route"] == route
                    and item["status"] == "target_changed"
                    for item in report["policy"]["blocking_items"]
                ))

    def test_french_target_changes_remain_visible_beside_stale_source(self):
        config = json.loads((ROOT / "i18n/sync.config.json").read_text())
        stale_route = "/about/"
        changed_routes = [
            route for route in config["in_scope_routes"]
            if route != stale_route
        ]
        self.assertGreaterEqual(len(changed_routes), 2)

        code, report = self.run_copied_site(
            stale_locales=("fr",),
            mutate_targets=[("fr", route) for route in changed_routes],
            blocking_locales=("fr",),
            align_ledger_to_copied_pages=True,
        )

        self.assertEqual(1, code)
        self.assertEqual(
            set(changed_routes),
            {
                item["route"]
                for item in report["target_changed"]
                if item["locale"] == "fr"
            },
        )
        for route in changed_routes:
            with self.subTest(route=route):
                self.assertTrue(any(
                    item["locale"] == "fr" and item["route"] == route
                    for item in report["target_changed"]
                ))
                self.assertTrue(any(
                    item["locale"] == "fr"
                    and item["route"] == route
                    and item["status"] == "target_changed"
                    for item in report["policy"]["blocking_items"]
                ))
        self.assertEqual(
            {stale_route},
            {
                item["route"]
                for item in report["policy"]["blocking_items"]
                if item["locale"] == "fr" and item["status"] == "stale"
            },
        )
        self.assertTrue(any(
            item["locale"] == "fr"
            and item["route"] == stale_route
            and item["status"] == "stale"
            for item in report["policy"]["blocking_items"]
        ))
        self.assertFalse(any(
            item["locale"] == "fr"
            and item["route"] == stale_route
            and item["status"] == "target_changed"
            for item in report["target_changed"]
        ))

    def test_german_and_spanish_target_drift_remains_advisory_for_every_route(self):
        config = json.loads((ROOT / "i18n/sync.config.json").read_text())
        for locale in ("de", "es"):
            for route in config["in_scope_routes"]:
                with self.subTest(locale=locale, route=route):
                    code, report = self.run_copied_site(
                        mutate_target=(locale, route),
                    )
                    self.assertEqual(0, code)
                    self.assertEqual([], report["policy"]["blocking_items"])
                    self.assertTrue(any(
                        item["locale"] == locale
                        and item["route"] == route
                        for item in report["target_changed"]
                    ))
                    self.assertTrue(any(
                        item["locale"] == locale
                        and item["route"] == route
                        and item["status"] == "target_changed"
                        for item in report["policy"]["advisory_items"]
                    ))

    def test_multiple_german_target_changes_remain_advisory_in_one_report(self):
        config = json.loads((ROOT / "i18n/sync.config.json").read_text())
        routes = config["in_scope_routes"]
        self.assertGreaterEqual(len(routes), 2)

        code, report = self.run_copied_site(
            mutate_targets=[("de", route) for route in routes],
        )

        self.assertEqual(0, code)
        self.assertEqual([], report["policy"]["blocking_items"])
        for route in routes:
            with self.subTest(route=route):
                self.assertTrue(any(
                    item["locale"] == "de" and item["route"] == route
                    for item in report["target_changed"]
                ))
                self.assertTrue(any(
                    item["locale"] == "de"
                    and item["route"] == route
                    and item["status"] == "target_changed"
                    for item in report["policy"]["advisory_items"]
                ))

    def test_stale_drafts_remain_advisory(self):
        code, report = self.run_copied_site(("de", "es"))
        self.assertEqual(0, code)
        self.assertEqual([], report["policy"]["blocking_items"])
        for locale in ("de", "es"):
            self.assertTrue(any(item["locale"] == locale and item["route"] == "/about/"
                                and item["status"] == "stale"
                                for item in report["policy"]["advisory_items"]))


if __name__ == "__main__":
    unittest.main()

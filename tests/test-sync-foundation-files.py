"""Disposable-repository safety tests for scripts/sync-foundation-files.py."""
from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "sync-foundation-files.py"
FILES = ["assets/css/theme.css", "assets/js/app.js", "assets/js/mermaid-init.js"]


def git(repo: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True)
    return result.stdout.strip()


def load_module():
    spec = importlib.util.spec_from_file_location("sync_foundation_files", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def remove_readonly(func, path, _exc_info):
    os.chmod(path, stat.S_IWRITE)
    func(path)


class SyncFoundationSafetyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.repos = {}
        for name in ("overkill-hill", "glee-fullytools", "askjamie"):
            repo = self.root / name
            repo.mkdir()
            git(repo, "init")
            git(repo, "config", "user.email", "safety@example.test")
            git(repo, "config", "user.name", "Safety Test")
            for relpath in FILES:
                path = repo / relpath
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("base\n", encoding="utf-8")
            git(repo, "add", ".")
            git(repo, "commit", "-m", "base")
            self.repos[name] = repo
        # The tested script derives this layout from its own path.
        destination = self.repos["overkill-hill"] / "scripts"
        destination.mkdir()
        shutil.copy2(SCRIPT, destination / SCRIPT.name)
        git(self.repos["overkill-hill"], "add", "scripts/sync-foundation-files.py")
        git(self.repos["overkill-hill"], "commit", "-m", "add sync utility")

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, *args: str):
        return subprocess.run([sys.executable, "scripts/sync-foundation-files.py", *args], cwd=self.repos["overkill-hill"], capture_output=True, text=True)

    def source_revision(self) -> str:
        return git(self.repos["overkill-hill"], "rev-parse", "HEAD")

    def write_release_record(self, source_revision: str, site_revisions: dict[str, str]) -> Path:
        record_path = self.root / "foundation-release.md"
        record = {
            "schema": "okhp3-shared-foundation-release-v1",
            "source": {"repository": "overkill-hill", "revision": source_revision},
            "site_revisions": site_revisions,
        }
        record_path.write_text(
            "Reviewed release record\n\n```json\n"
            + json.dumps(record, indent=2)
            + "\n```\n",
            encoding="utf-8",
        )
        return record_path

    def verify_release_record(self, record_path: Path, report_path: Path | None = None):
        args = [
            "--verify",
            "--release-record", str(record_path),
            "--repo-path", "overkill-hill=.",
            "--repo-path", f"glee-fullytools={self.repos['glee-fullytools']}",
            "--repo-path", f"askjamie={self.repos['askjamie']}",
        ]
        if report_path:
            args.extend(["--report-file", str(report_path)])
        return self.invoke(*args)

    def test_lock_is_untouched_and_blocks_writes(self):
        target = self.repos["askjamie"] / FILES[0]
        target.write_text("different\n", encoding="utf-8")
        git(self.repos["askjamie"], "add", FILES[0])
        git(self.repos["askjamie"], "commit", "-m", "different")
        lock = self.repos["glee-fullytools"] / ".git" / "index.lock"
        lock.write_text("do not move\n", encoding="utf-8")
        result = self.invoke("--apply", "--file", "theme.css", "--source-repo", "overkill-hill", "--source-revision", self.source_revision())
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(lock.exists())
        self.assertEqual(lock.read_text(encoding="utf-8"), "do not move\n")
        self.assertEqual(target.read_text(encoding="utf-8"), "different\n")

    def test_common_git_lock_in_linked_worktree_blocks_writes(self):
        linked = self.repos["glee-fullytools"]
        # ``onerror`` is retained for the Python 3.11 CI runtime; ``onexc``
        # was introduced later and has the same callback shape here.
        shutil.rmtree(linked, onerror=remove_readonly)
        git(self.repos["overkill-hill"], "worktree", "add", "--detach", str(linked))
        linked_theme = linked / FILES[0]
        linked_theme.write_text("linked version\n", encoding="utf-8")
        git(linked, "add", FILES[0])
        git(linked, "commit", "-m", "linked variant")
        common = Path(git(linked, "rev-parse", "--path-format=absolute", "--git-common-dir"))
        lock = common / "packed-refs.lock"
        lock.write_text("do not move\n", encoding="utf-8")
        result = self.invoke("--apply", "--file", "theme.css", "--source-repo", "overkill-hill", "--source-revision", self.source_revision())
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertTrue(lock.exists())
        self.assertEqual(lock.read_text(encoding="utf-8"), "do not move\n")
        self.assertEqual(linked_theme.read_text(encoding="utf-8"), "linked version\n")
        self.assertIn("common Git directory", result.stdout)

    def test_dirty_target_bytes_are_untouched(self):
        target = self.repos["askjamie"] / FILES[0]
        target.write_text("user work\n", encoding="utf-8")
        result = self.invoke("--apply", "--file", "theme.css", "--source-repo", "overkill-hill", "--source-revision", self.source_revision())
        self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        self.assertEqual(target.read_text(encoding="utf-8"), "user work\n")

    def test_write_without_approved_source_is_rejected(self):
        result = self.invoke("--apply", "--file", "theme.css")
        self.assertEqual(result.returncode, 4, result.stdout + result.stderr)
        self.assertIn("writes require", result.stdout)

    def test_dry_run_reports_each_site_revision_and_fingerprint(self):
        result = self.invoke("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        inspection = report["inspection"]
        self.assertEqual(len(inspection), len(FILES))
        for file_report in inspection:
            self.assertEqual(file_report["status"], "in-sync")
            self.assertEqual(set(file_report["sites"]), set(self.repos))
            for name, site in file_report["sites"].items():
                self.assertEqual(site["site"], {"overkill-hill": "OKH", "glee-fullytools": "Glee", "askjamie": "AskJamie"}[name])
                self.assertEqual(site["revision"], git(self.repos[name], "rev-parse", "HEAD"))
                self.assertEqual(len(site["sha256"]), 64)

    def test_dry_run_identifies_drift_site_and_revision(self):
        target = self.repos["askjamie"] / FILES[0]
        target.write_text("drifted\n", encoding="utf-8")
        git(self.repos["askjamie"], "add", FILES[0])
        git(self.repos["askjamie"], "commit", "-m", "drift")
        revision = git(self.repos["askjamie"], "rev-parse", "HEAD")

        result = self.invoke("--json")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        theme_report = next(item for item in report["inspection"] if item["file"] == FILES[0])
        self.assertEqual(theme_report["status"], "diverged")
        self.assertIn("askjamie", theme_report["groups"][theme_report["sites"]["askjamie"]["sha256"]])
        self.assertEqual(theme_report["sites"]["askjamie"]["site"], "AskJamie")
        self.assertEqual(theme_report["sites"]["askjamie"]["revision"], revision)

    def test_relative_repo_path_overrides_resolve_from_checkout_root(self):
        pins = [f"{name}={git(repo, 'rev-parse', 'HEAD')}" for name, repo in self.repos.items()]
        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", git(self.repos["overkill-hill"], "rev-parse", "HEAD"),
            "--repo-path", "overkill-hill=.",
            "--repo-path", "glee-fullytools=../glee-fullytools",
            "--repo-path", "askjamie=../askjamie",
            *sum((["--site-revision", pin] for pin in pins), []),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["verification"]["status"], "passed")

    def test_verify_reads_all_assets_from_pinned_revisions(self):
        pins = [f"{name}={git(repo, 'rev-parse', 'HEAD')}" for name, repo in self.repos.items()]
        # A working-tree edit must not affect immutable revision verification.
        (self.repos["askjamie"] / FILES[0]).write_text("uncommitted drift\n", encoding="utf-8")
        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", git(self.repos["overkill-hill"], "rev-parse", "HEAD"),
            *sum((["--site-revision", pin] for pin in pins), []),
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(report["verification"]["status"], "passed")
        self.assertEqual(len(report["verification"]["fingerprints"]), len(FILES))
        for fingerprint in report["verification"]["fingerprints"]:
            self.assertEqual(set(fingerprint["sites"]), set(self.repos))
            expected = fingerprint["expected"]["sha256"]
            self.assertTrue(all(site["sha256"] == expected for site in fingerprint["sites"].values()))

    def test_release_record_is_single_source_and_detects_unreviewed_current_foundation(self):
        pins = {
            name: git(repo, "rev-parse", "HEAD")
            for name, repo in self.repos.items()
        }
        approved_revision = self.source_revision()
        record_path = self.write_release_record(approved_revision, pins)

        baseline_file = self.root / "baseline-report.json"
        baseline = self.verify_release_record(record_path, baseline_file)
        self.assertEqual(baseline.returncode, 0, baseline.stdout + baseline.stderr)
        baseline_report = json.loads(baseline.stdout)["verification"]["current_source_review"]
        self.assertEqual(baseline_report["status"], "current")
        self.assertEqual(baseline_report["changed_assets"], [])
        self.assertEqual(json.loads(baseline_file.read_text()), json.loads(baseline.stdout))

        source = self.repos["overkill-hill"]
        (source / "index.html").write_text(
            "<main>Updated page content</main>\n", encoding="utf-8"
        )
        git(source, "add", "index.html")
        git(source, "commit", "-m", "update page content")

        content_file = self.root / "content-only-report.json"
        content_only = self.verify_release_record(record_path, content_file)
        self.assertEqual(content_only.returncode, 0, content_only.stdout + content_only.stderr)
        content_report = json.loads(content_only.stdout)
        self.assertEqual(json.loads(content_file.read_text()), content_report)
        content_review = content_report["verification"]["current_source_review"]
        self.assertEqual(content_review["candidate_revision"], self.source_revision())
        self.assertEqual(content_review["approved_revision"], approved_revision)
        self.assertEqual(content_review["status"], "current")
        self.assertEqual(content_review["changed_assets"], [])

        (source / FILES[0]).write_text("proposed foundation change\n", encoding="utf-8")
        git(source, "add", FILES[0])
        git(source, "commit", "-m", "proposed unreviewed foundation change")

        stale_file = self.root / "stale-report.json"
        stale = self.verify_release_record(record_path, stale_file)
        self.assertEqual(stale.returncode, 1, stale.stdout + stale.stderr)
        report = json.loads(stale.stdout)
        self.assertEqual(json.loads(stale_file.read_text()), report)
        review = report["verification"]["current_source_review"]
        self.assertEqual(review["status"], "stale-approval")
        self.assertEqual(review["changed_assets"], [FILES[0]])
        self.assertIn("new owner-reviewed approval is required", report["problems"][0])

    def test_release_record_requires_new_approval_after_source_foundation_deletion(self):
        pins = {
            name: git(repo, "rev-parse", "HEAD")
            for name, repo in self.repos.items()
        }
        approved_revision = self.source_revision()
        record_path = self.write_release_record(approved_revision, pins)
        source = self.repos["overkill-hill"]

        git(source, "rm", FILES[0])
        git(source, "commit", "-m", "delete shared foundation file")
        candidate_revision = self.source_revision()

        report_path = self.root / "deleted-foundation-report.json"
        result = self.verify_release_record(record_path, report_path)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text()), report)

        review = report["verification"]["current_source_review"]
        self.assertEqual(review["status"], "stale-approval")
        self.assertEqual(review["approved_revision"], approved_revision)
        self.assertEqual(review["candidate_revision"], candidate_revision)
        self.assertEqual(
            review["changed_assets"],
            [f"{FILES[0]} (could not compare immutable revisions)"],
        )
        self.assertIn(FILES[0], report["problems"][0])
        self.assertIn("new owner-reviewed approval is required", report["problems"][0])

    def test_release_record_requires_new_approval_after_source_foundation_rename(self):
        pins = {
            name: git(repo, "rev-parse", "HEAD")
            for name, repo in self.repos.items()
        }
        approved_revision = self.source_revision()
        record_path = self.write_release_record(approved_revision, pins)
        source = self.repos["overkill-hill"]
        renamed_path = "assets/css/theme-renamed.css"

        git(source, "mv", FILES[0], renamed_path)
        git(source, "commit", "-m", "rename shared foundation file")
        candidate_revision = self.source_revision()

        self.assertEqual(
            git(source, "show", f"{approved_revision}:{FILES[0]}"),
            git(source, "show", f"{candidate_revision}:{renamed_path}"),
        )
        report_path = self.root / "renamed-foundation-report.json"
        result = self.verify_release_record(record_path, report_path)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text()), report)

        review = report["verification"]["current_source_review"]
        self.assertEqual(review["status"], "stale-approval")
        self.assertEqual(review["approved_revision"], approved_revision)
        self.assertEqual(review["candidate_revision"], candidate_revision)
        self.assertEqual(
            review["changed_assets"],
            [f"{FILES[0]} (could not compare immutable revisions)"],
        )
        self.assertIn(FILES[0], report["problems"][0])
        self.assertIn("new owner-reviewed approval is required", report["problems"][0])

    def test_release_record_loader_emits_validated_pins(self):
        pins = {
            name: git(repo, "rev-parse", "HEAD")
            for name, repo in self.repos.items()
        }
        record_path = self.write_release_record(self.source_revision(), pins)
        env_path = self.root / "github-env"
        output_path = self.root / "github-output"

        result = subprocess.run(
            [
                sys.executable, "scripts/sync-foundation-files.py",
                "--load-release-record", str(record_path),
                "--github-env-file", str(env_path),
                "--github-output-file", str(output_path),
            ],
            cwd=self.repos["overkill-hill"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(f"THEME_CONTROL_OKH_REVISION={pins['overkill-hill']}", env_path.read_text())
        self.assertIn(f"theme_control_glee_revision={pins['glee-fullytools']}", output_path.read_text())

    def test_verify_names_pinned_site_revision_asset_and_fingerprint(self):
        askjamie = self.repos["askjamie"]
        (askjamie / FILES[0]).write_text("diverged\n", encoding="utf-8")
        git(askjamie, "add", FILES[0])
        git(askjamie, "commit", "-m", "diverged foundation")
        pins = [f"{name}={git(repo, 'rev-parse', 'HEAD')}" for name, repo in self.repos.items()]
        report_path = self.root / "mismatch-report.json"
        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", git(self.repos["overkill-hill"], "rev-parse", "HEAD"),
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text()), report)
        mismatch = report["verification"]["mismatches"][0]
        self.assertEqual(mismatch["site"], "AskJamie")
        self.assertEqual(mismatch["revision"], pins[2].split("=", 1)[1])
        self.assertEqual(mismatch["asset"], FILES[0])
        self.assertNotEqual(mismatch["actual_fingerprint"], mismatch["expected_fingerprint"])
        self.assertIn("AskJamie revision", result.stdout)

    def test_verify_reports_missing_foundation_asset_as_pinned_drift(self):
        askjamie = self.repos["askjamie"]
        git(askjamie, "rm", FILES[0])
        git(askjamie, "commit", "-m", "remove pinned foundation asset")
        askjamie_revision = git(askjamie, "rev-parse", "HEAD")
        pins = [
            f"{name}={askjamie_revision if name == 'askjamie' else git(repo, 'rev-parse', 'HEAD')}"
            for name, repo in self.repos.items()
        ]
        source = self.repos["overkill-hill"]
        source_revision = git(source, "rev-parse", "HEAD")
        expected_fingerprint = hashlib.sha256(subprocess.check_output(
            ["git", "show", f"{source_revision}:{FILES[0]}"], cwd=source,
        )).hexdigest()
        report_path = self.root / "missing-foundation-mismatch-report.json"

        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", source_revision,
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)

        verification = report["verification"]
        mismatch = verification["mismatches"][0]
        self.assertEqual(mismatch["site"], "AskJamie")
        self.assertEqual(mismatch["revision"], askjamie_revision)
        self.assertEqual(mismatch["asset"], FILES[0])
        self.assertEqual(mismatch["expected_fingerprint"], expected_fingerprint)
        self.assertEqual(mismatch["actual_fingerprint"], "missing")

        site_report = verification["sites"]["askjamie"]
        self.assertNotEqual(site_report.get("status"), "unavailable")
        self.assertEqual(site_report["revision"], askjamie_revision)
        self.assertEqual(site_report["pinned_revision"], askjamie_revision)
        self.assertEqual(site_report["files"][FILES[0]]["sha256"], "missing")
        self.assertIsNone(site_report["files"][FILES[0]]["bytes"])
        self.assertIn(
            f"AskJamie revision {askjamie_revision} asset {FILES[0]}",
            " ".join(report["problems"]),
        )

    def test_verify_retains_unavailable_site_pin_in_failure_report(self):
        unavailable_pin = "1" * 40
        pins = [
            f"{name}={unavailable_pin if name == 'glee-fullytools' else git(repo, 'rev-parse', 'HEAD')}"
            for name, repo in self.repos.items()
        ]
        report_path = self.root / "unavailable-site-report.json"
        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", self.source_revision(),
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )

        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)
        verification = report["verification"]
        unavailable = verification["sites"]["glee-fullytools"]
        self.assertEqual(unavailable["site"], "Glee")
        self.assertEqual(unavailable["status"], "unavailable")
        self.assertEqual(unavailable["revision"], None)
        self.assertEqual(unavailable["pinned_revision"], unavailable_pin)
        self.assertTrue(unavailable["error"])
        self.assertIn("Glee revision " + unavailable_pin, " ".join(report["problems"]))

        for fingerprint in verification["fingerprints"]:
            site = fingerprint["sites"]["glee-fullytools"]
            self.assertEqual(site["site"], "Glee")
            self.assertEqual(site["status"], "unavailable")
            self.assertEqual(site["pinned_revision"], unavailable_pin)
            self.assertIsNone(site["sha256"])
            self.assertIsNone(site["bytes"])
            self.assertTrue(site["error"])

    def test_verify_reports_omitted_site_pin_in_every_asset_fingerprint(self):
        pins = [
            f"{name}={git(repo, 'rev-parse', 'HEAD')}"
            for name, repo in self.repos.items()
            if name != "glee-fullytools"
        ]
        source_revision = git(self.repos["overkill-hill"], "rev-parse", "HEAD")
        report_path = self.root / "omitted-site-pin-report.json"

        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", source_revision,
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)

        verification = report["verification"]
        omitted = verification["sites"]["glee-fullytools"]
        self.assertEqual(omitted["site"], "Glee")
        self.assertEqual(omitted["status"], "unavailable")
        self.assertIsNone(omitted["revision"])
        self.assertIsNone(omitted["pinned_revision"])
        self.assertEqual(omitted["error"], "missing pinned commit revision")
        self.assertIn("Glee: missing pinned commit revision", report["problems"])

        fingerprints = verification["fingerprints"]
        self.assertEqual([item["asset"] for item in fingerprints], FILES)
        for fingerprint in fingerprints:
            site = fingerprint["sites"]["glee-fullytools"]
            self.assertEqual(site["site"], "Glee")
            self.assertEqual(site["status"], "unavailable")
            self.assertIsNone(site["revision"])
            self.assertIsNone(site["pinned_revision"])
            self.assertIsNone(site["sha256"])
            self.assertIsNone(site["bytes"])
            self.assertEqual(site["error"], omitted["error"])

    def test_verify_lists_unavailable_asset_comparisons_when_source_pin_is_unavailable(self):
        unavailable_source_pin = "f" * 40
        pins = [
            f"{name}={git(repo, 'rev-parse', 'HEAD')}"
            for name, repo in self.repos.items()
        ]
        report_path = self.root / "unavailable-source-report.json"

        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", unavailable_source_pin,
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(result.stdout)
        self.assertEqual(json.loads(report_path.read_text(encoding="utf-8")), report)

        verification = report["verification"]
        self.assertEqual(verification["status"], "unavailable")
        source = verification["source"]
        self.assertEqual(source["repository"], "overkill-hill")
        self.assertEqual(source["revision"], unavailable_source_pin)
        self.assertEqual(source["pinned_revision"], unavailable_source_pin)
        self.assertEqual(source["status"], "unavailable")
        self.assertTrue(source["error"])
        self.assertIn(unavailable_source_pin, " ".join(report["problems"]))
        self.assertIn(source["error"], " ".join(report["problems"]))

        fingerprints = verification["fingerprints"]
        self.assertEqual([item["asset"] for item in fingerprints], FILES)
        for item in fingerprints:
            self.assertEqual(item["status"], "unavailable")
            self.assertEqual(item["error"], source["error"])
            self.assertEqual(item["expected"]["site"], "OKH")
            self.assertEqual(item["expected"]["revision"], unavailable_source_pin)
            self.assertIsNone(item["expected"]["sha256"])
            self.assertIsNone(item["expected"]["bytes"])
            self.assertEqual(item["sites"], {})

    def test_verify_mismatch_order_is_stable_across_site_pin_argument_orders(self):
        drift = {
            ("glee-fullytools", FILES[1]): "Glee app drift\n",
            ("askjamie", FILES[0]): "AskJamie theme drift\n",
        }
        site_revisions = {}
        actual_fingerprints = {}
        for (name, asset), content in drift.items():
            repo = self.repos[name]
            (repo / asset).write_text(content, encoding="utf-8")
            git(repo, "add", asset)
            git(repo, "commit", "-m", f"drift {asset}")
            site_revisions[name] = git(repo, "rev-parse", "HEAD")
            actual_fingerprints[(name, asset)] = hashlib.sha256(content.encode("utf-8")).hexdigest()

        pins = []
        for name, repo in self.repos.items():
            revision = site_revisions.get(name) or git(repo, "rev-parse", "HEAD")
            pins.append(f"{name}={revision}")
        source = self.repos["overkill-hill"]
        source_revision = git(source, "rev-parse", "HEAD")
        expected_fingerprints = {
            asset: hashlib.sha256(subprocess.check_output(
                ["git", "show", f"{source_revision}:{asset}"], cwd=source,
            )).hexdigest()
            for _, asset in drift
        }
        report_path = self.root / "multiple-mismatches-report.json"
        result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", source_revision,
            *sum((["--site-revision", pin] for pin in pins), []),
            "--report-file", str(report_path),
        )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        report = json.loads(report_path.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(result.stdout), report)

        reversed_report_path = self.root / "reversed-multiple-mismatches-report.json"
        reversed_result = self.invoke(
            "--verify",
            "--source-repo", "overkill-hill",
            "--source-revision", source_revision,
            *sum((["--site-revision", pin] for pin in reversed(pins)), []),
            "--report-file", str(reversed_report_path),
        )
        self.assertEqual(reversed_result.returncode, 1, reversed_result.stdout + reversed_result.stderr)
        reversed_report = json.loads(reversed_report_path.read_text(encoding="utf-8"))
        self.assertEqual(json.loads(reversed_result.stdout), reversed_report)

        mismatches = report["verification"]["mismatches"]
        self.assertEqual(len(mismatches), len(drift))
        self.assertEqual(mismatches, reversed_report["verification"]["mismatches"])
        self.assertEqual(
            [(item["site"], item["asset"]) for item in mismatches],
            [("AskJamie", FILES[0]), ("Glee", FILES[1])],
        )
        actual_mismatches = {
            (item["site"], item["revision"], item["asset"]): (
                item["expected_fingerprint"],
                item["actual_fingerprint"],
            )
            for item in mismatches
        }
        expected_mismatches = {
            (
                {"glee-fullytools": "Glee", "askjamie": "AskJamie"}[name],
                site_revisions[name],
                asset,
            ): (expected_fingerprints[asset], actual_fingerprints[(name, asset)])
            for name, asset in drift
        }
        self.assertEqual(actual_mismatches, expected_mismatches)

    def test_failing_hook_prevents_commit_and_accounts_for_output(self):
        module = load_module()
        glee = self.repos["glee-fullytools"]
        (glee / FILES[0]).write_text("older\n", encoding="utf-8")
        git(glee, "add", FILES[0])
        git(glee, "commit", "-m", "older")
        fail = glee / "scripts" / "fail.py"
        fail.parent.mkdir(exist_ok=True)
        fail.write_text("from pathlib import Path\nPath('generated.txt').write_text('made')\nraise SystemExit(1)\n", encoding="utf-8")
        git(glee, "add", "scripts/fail.py")
        git(glee, "commit", "-m", "failing generator")
        module.POST_WRITE_HOOKS = {"glee-fullytools": {FILES[0]: [[sys.executable, "scripts/fail.py"]]}}
        before = git(glee, "rev-parse", "HEAD")
        with redirect_stdout(io.StringIO()), patch.object(module, "mirror_root", return_value=self.root), patch.object(
            sys, "argv", [str(SCRIPT), "--commit", "--file", "theme.css", "--source-repo", "overkill-hill", "--source-revision", self.source_revision()]
        ):
            self.assertEqual(module.main(), 5)
        self.assertEqual(git(glee, "rev-parse", "HEAD"), before)
        status = git(glee, "status", "--short")
        self.assertIn("M assets/css/theme.css", status)
        self.assertIn("?? generated.txt", status)


class ReleaseRecordDuplicateKeyTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="foundation-release-keys-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.record = {
            "schema": "okhp3-shared-foundation-release-v1",
            "source": {"repository": "overkill-hill", "revision": "1" * 40},
            "site_revisions": {
                "overkill-hill": "2" * 40,
                "glee-fullytools": "3" * 40,
                "askjamie": "4" * 40,
            },
        }

    def duplicate_records(self):
        raw = json.dumps(self.record)
        for label, key, value in (
            ("root", "schema", self.record["schema"]),
            ("source", "revision", "1" * 40),
            ("site", "askjamie", "4" * 40),
        ):
            member = f'{json.dumps(key)}: {json.dumps(value)}'
            # Identical root duplicates are still ambiguous; nested duplicates
            # would otherwise silently select a different, well-formed SHA.
            duplicate = member if label == "root" else f'"{key}": "{"f" * 40}"'
            yield label, key, raw.replace(member, f"{member}, {duplicate}", 1)
        yield "deep", "label", raw[:-1] + ', "metadata": {"notes": [{"label": "first", "label": "second"}]}}'

    def write_record(self, raw):
        path = self.root / "release.md"
        path.write_text(f"```json\n{raw}\n```\n", encoding="utf-8")
        return path

    def test_loader_rejects_duplicate_keys_at_every_object_depth(self):
        module = load_module()
        for label, key, raw in self.duplicate_records():
            with self.subTest(location=label):
                path = self.write_record(raw)
                with self.assertRaisesRegex(ValueError, f"duplicate JSON key '{key}'") as raised:
                    module.load_release_record(path)
                self.assertIn(str(path), str(raised.exception))
        self.assertEqual(module.load_release_record(self.write_record(json.dumps(self.record))), self.record)

    def test_duplicate_records_do_not_emit_pins_or_verification_reports(self):
        outputs = [self.root / name for name in ("github-env", "github-output", "report.json")]
        for label, key, raw in self.duplicate_records():
            for mode in ("load", "verify"):
                for existing in (False, True):
                    with self.subTest(location=label, mode=mode, existing_outputs=existing):
                        for output in outputs:
                            if existing:
                                output.write_bytes(b"preserve existing evidence\n")
                            else:
                                output.unlink(missing_ok=True)
                        path = self.write_record(raw)
                        args = ["--load-release-record", str(path)] if mode == "load" else [
                            "--verify", "--release-record", str(path), "--report-file", str(outputs[2]),
                            *sum((["--repo-path", f"{name}={self.root / name}"] for name in self.record["site_revisions"]), []),
                        ]
                        result = subprocess.run(
                            [sys.executable, str(SCRIPT), *args,
                             "--github-env-file", str(outputs[0]), "--github-output-file", str(outputs[1])],
                            cwd=self.root, capture_output=True, text=True,
                        )
                        self.assertEqual(result.returncode, 4 if mode == "load" else 2, result.stdout + result.stderr)
                        self.assertIn(f"duplicate JSON key '{key}'", result.stdout + result.stderr)
                        self.assertNotIn('"status": "loaded"', result.stdout)
                        for output in outputs:
                            if existing:
                                self.assertEqual(output.read_bytes(), b"preserve existing evidence\n")
                            else:
                                self.assertFalse(output.exists(), f"invalid record emitted {output.name}")


if __name__ == "__main__":
    unittest.main()

"""Tests for scripts/record-foundation-release.py, in throwaway repositories."""
from __future__ import annotations

import importlib.util
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("record_foundation_release", ROOT / "scripts/record-foundation-release.py")
tool = importlib.util.module_from_spec(spec)
spec.loader.exec_module(tool)
SITES = tool.sync.REPO_DIRS
FILES = tool.sync.FOUNDATION_FILES


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


class CommittedRecordTests(unittest.TestCase):
    def test_the_workflow_names_the_same_commits_as_the_current_record(self):
        tool.check(ROOT)


class RecordFoundationReleaseTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repos = {name: Path(temp.name) / name for name in SITES}
        for repo in self.repos.values():
            repo.mkdir()
            git(repo, "init", "-q")
            git(repo, "config", "user.email", "record@example.test")
            git(repo, "config", "user.name", "Record Test")
        self.old = {name: self.commit(name, "one") for name in SITES}
        self.root = self.repos["overkill-hill"]
        # The real workflow and README, so that a change to their layout fails here.
        for path in (tool.WORKFLOW, tool.README):
            (self.root / path).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(ROOT / path, self.root / path)
        text = tool.read(self.root / tool.WORKFLOW)
        for name, sha in tool.workflow_pins(text).items():
            text = text.replace(sha, self.old[name])
        (self.root / tool.WORKFLOW).write_text(text, encoding="utf-8")
        self.record = self.root / tool.RECORDS / "foundation-release-2026-01-01.md"
        self.record.parent.mkdir(parents=True)
        files = tool.fingerprints(self.repos, self.old)
        self.record.write_text(tool.render("2026-01-01", self.record, self.old, self.old, files), encoding="utf-8")
        self.point_to(self.record.name)
        self.merge_record()

    def merge_record(self):
        git(self.root, "add", "-A")
        git(self.root, "commit", "-qm", "record")
        git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")

    def point_to(self, name):
        text = tool.POINTER_RE.sub(lambda match: match[1] + name + match[3], tool.read(self.root / tool.README))
        (self.root / tool.README).write_text(text, encoding="utf-8")

    def commit(self, name, content, on_main=True, paths=FILES):
        repo = self.repos[name]
        for path in paths:
            (repo / path).parent.mkdir(parents=True, exist_ok=True)
            (repo / path).write_text(f"{path} {content}\n", encoding="utf-8")
        git(repo, "add", "--", *paths)
        git(repo, "commit", "-qm", f"{name} {content}")  # the name keeps the commit IDs apart
        sha = git(repo, "rev-parse", "HEAD")
        if on_main:
            git(repo, "update-ref", "refs/remotes/origin/main", sha)
        return sha

    def release(self, chosen=None, date="2026-02-02"):
        return tool.release(self.root, self.repos, chosen or {}, date, fetch=False)

    def assert_unchanged(self, before):
        self.assertEqual(before, self.snapshot())

    def snapshot(self):
        return {path: path.read_bytes() for path in
                [self.root / tool.WORKFLOW, self.root / tool.README, *sorted(self.record.parent.iterdir())]}

    def test_a_new_version_updates_every_place_that_names_a_commit(self):
        before = tool.read(self.root / tool.WORKFLOW)
        new = {name: self.commit(name, "two") for name in SITES}
        target = self.release()
        self.assertEqual(target.name, "foundation-release-2026-02-02.md")
        self.assertEqual(tool.check(self.root), (target, new))
        after = tool.read(self.root / tool.WORKFLOW)
        for name in SITES:
            before = before.replace(self.old[name], new[name])
        self.assertEqual(after, before, "only the commits may change")
        self.assertIn("[the 2026-01-01 record](foundation-release-2026-01-01.md)", tool.read(target))

    def test_commits_that_leave_the_shared_files_alone_need_no_record(self):
        new = self.commit("askjamie", "page", paths=["index.html"])
        before = self.snapshot()
        self.assertIsNone(self.release())
        self.assert_unchanged(before)
        self.assertIsNotNone(self.release({"askjamie": new}), "a named commit is always recorded")

    def test_a_site_that_has_not_synced_is_refused(self):
        self.commit("overkill-hill", "two")
        self.commit("glee-fullytools", "two")
        before = self.snapshot()
        with self.assertRaisesRegex(tool.RecordError, "Sync them first(.|\n)*AskJamie"):
            self.release()
        self.assert_unchanged(before)

    def test_a_commit_outside_main_or_a_short_one_is_refused(self):
        draft = self.commit("askjamie", "one draft", on_main=False, paths=["index.html"])
        before = self.snapshot()
        for sha, message in ((draft, "not on origin/main"), (self.old["askjamie"][:7], "full 40-character")):
            with self.subTest(sha=sha), self.assertRaisesRegex(tool.RecordError, message):
                self.release({"askjamie": sha})
        self.assert_unchanged(before)

    def test_a_second_record_on_one_day_gets_its_own_file(self):
        for content in ("two", "three"):
            for name in SITES:
                self.commit(name, content)
            target = self.release()
            self.merge_record()
        self.assertEqual(target.name, "foundation-release-2026-02-02-2.md")
        self.assertIn("release: 2026-02-02-2\n", tool.read(target))

    def test_an_uppercase_commit_is_written_in_lowercase(self):
        new = self.commit("askjamie", "page", paths=["index.html"])
        self.release({"askjamie": new.upper()})
        self.assertEqual(tool.check(self.root)[1]["askjamie"], new)

    def test_a_checkout_behind_its_main_is_refused(self):
        behind = git(self.root, "rev-parse", "HEAD")
        for name in SITES:
            self.commit(name, "two")
        self.release()
        self.merge_record()
        git(self.root, "checkout", "-q", behind)
        for name in SITES[1:]:
            self.commit(name, "one")
        before = self.snapshot()
        with self.assertRaisesRegex(tool.RecordError, "up to date"):
            self.release({name: git(self.repos[name], "rev-parse", "origin/main") for name in SITES[1:]}
                         | {"overkill-hill": behind})
        self.assert_unchanged(before)

    def test_a_failed_write_leaves_everything_as_it_was(self):
        for name in SITES:
            self.commit(name, "two")
        before = self.snapshot()
        with patch.object(tool, "check", side_effect=[tool.check(self.root), OSError("disk full")]):
            with self.assertRaisesRegex(OSError, "disk full"):
                self.release()
        self.assert_unchanged(before)

    def test_places_that_disagree_are_reported(self):
        path = self.root / tool.WORKFLOW
        text = tool.read(path)
        other = "f" * 40
        line = f"{tool.VARIABLES['askjamie']}: "
        cases = {
            "names two different": text.replace(line + self.old["askjamie"], line + other),
            "but .github/workflows": text.replace(self.old["askjamie"], other),
            "once as a variable": text.replace('{"name":"Glee"', '{"name":"Other"'),
        }
        for message, changed in cases.items():
            path.write_text(changed, encoding="utf-8")
            with self.subTest(message=message), self.assertRaisesRegex(tool.RecordError, message):
                tool.check(self.root)
        path.write_text(text, encoding="utf-8")
        self.point_to("foundation-release-2026-03-03.md")
        with self.assertRaisesRegex(tool.RecordError, "does not exist"):
            tool.check(self.root)


if __name__ == "__main__":
    unittest.main()

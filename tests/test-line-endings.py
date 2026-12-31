"""Keep checkouts free of line-ending noise on every host.

On October 1, 2026 a Windows clone with core.autocrlf=true, read by a Git without
that setting, listed about 1,000 unchanged files as modified. The default rule in
.gitattributes prevents that. These tests use the real .gitattributes file.
"""
from pathlib import Path
import os
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_RULE = "* text=auto eol=lf"
FIXTURES = {
    "page.html": b"<p>one</p>\n<p>two</p>\n",
    "scripts/tool.py": b"print(1)\nprint(2)\n",
    "legacy-crlf.txt": b"one\r\ntwo\r\n",
    "legacy-mixed.txt": b"one\r\ntwo\n",
    "image.png": b"\x89PNG\r\n\x1a\n\x00\x00data\r\n",
    "assets/murderbird/v2/record.json": b"{\r\n}\r\n",
}


def git(cwd, *args):
    # Ignore the host's own Git settings so that each test sets autocrlf itself.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    result = subprocess.run(
        ["git", "-c", "safe.directory=*", "-c", "user.name=test", "-c", "user.email=test@example.invalid", *args],
        cwd=cwd, env=env, capture_output=True, text=True,
    )
    if result.returncode:
        raise AssertionError(f"git {' '.join(args)}: {result.stderr}")
    return result.stdout


class LineEndingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def windows_clone_read_elsewhere(self, attributes):
        """Check out with autocrlf=true, then list changes with autocrlf=false."""
        source = self.base / "source"
        source.mkdir()
        git(source, "init", "-q")
        for name, data in FIXTURES.items():
            path = source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
        # Store the bytes as they are, then add the rules, as this repository did.
        git(source, "-c", "core.autocrlf=false", "add", ".")
        git(source, "commit", "-qm", "files")
        (source / ".gitattributes").write_bytes(attributes)
        git(source, "-c", "core.autocrlf=false", "add", ".gitattributes")
        git(source, "commit", "-qm", "rules")

        clone = self.base / "clone"
        git(self.base, "clone", "-q", "-c", "core.autocrlf=true", str(source), str(clone))
        git(clone, "config", "core.autocrlf", "false")
        # A new mtime makes Git compare content instead of trusting its index.
        for name in FIXTURES:
            os.utime(clone / name, (1, 1))
        return clone, git(clone, "diff", "--name-only").split()

    def test_windows_checkout_is_clean_and_keeps_every_byte(self):
        clone, changed = self.windows_clone_read_elsewhere((ROOT / ".gitattributes").read_bytes())
        self.assertEqual(changed, [])
        for name, data in FIXTURES.items():
            self.assertEqual((clone / name).read_bytes(), data, name)

    def test_fixture_shows_the_noise_without_the_default_rule(self):
        lines = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
        rules = "\n".join(line for line in lines if line != DEFAULT_RULE) + "\n"
        _, changed = self.windows_clone_read_elsewhere(rules.encode())
        self.assertIn("page.html", changed)
        self.assertIn("scripts/tool.py", changed)

    def test_default_rule_is_first(self):
        lines = (ROOT / ".gitattributes").read_text(encoding="utf-8").splitlines()
        rules = [line for line in lines if line.strip() and not line.startswith("#")]
        self.assertEqual(rules[0], DEFAULT_RULE)

    @unittest.skipUnless((ROOT / ".git").exists(), "needs the repository's Git index")
    def test_byte_exact_paths_keep_their_override(self):
        paths = [
            "assets/murderbird/v2/manifest.json",
            "assets/fonts/dm-sans-license.txt",
            "assets/vendor/mermaid/VERSION",
        ]
        for path in paths:
            with self.subTest(path=path):
                self.assertTrue((ROOT / path).is_file())
                self.assertIn("text: unset", git(ROOT, "check-attr", "text", "--", path))


if __name__ == "__main__":
    if shutil.which("git") is None:
        raise SystemExit("git is required")
    unittest.main()

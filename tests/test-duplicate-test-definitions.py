#!/usr/bin/env python3
"""Regression tests for the repository-wide Python test-name check."""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

checker_path = ROOT / "scripts" / "check-duplicate-test-definitions.py"
spec = importlib.util.spec_from_file_location(
    "check_duplicate_test_definitions",
    checker_path,
)
if spec is None or spec.loader is None:
    raise RuntimeError(f"could not load {checker_path}")
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)

duplicate_class_methods = checker.duplicate_class_methods
duplicate_test_definitions = checker.duplicate_test_definitions
find_script_modules = checker.find_script_modules
find_test_modules = checker.find_test_modules


class DuplicateTestDefinitionTests(unittest.TestCase):
    def test_duplicate_regular_and_async_class_methods_are_reported(self):
        source = """
class Example:
    def run(self):
        pass

    async def run(self):
        pass
"""
        duplicates = duplicate_class_methods(source, Path("example.py"))
        self.assertEqual(len(duplicates), 1)
        self.assertIn("Example.run", duplicates[0])
        self.assertIn("first defined at line 3", duplicates[0])

    def test_duplicate_non_test_helper_methods_are_reported(self):
        source = """
class Example:
    def helper(self):
        pass

    def helper(self):
        pass
"""
        self.assertEqual(
            len(duplicate_class_methods(source, Path("example.py"))),
            1,
        )

    def test_same_method_name_in_separate_and_nested_classes_is_allowed(self):
        source = """
class First:
    def run(self):
        pass

    class Inner:
        def run(self):
            pass

class Second:
    def run(self):
        pass
"""
        self.assertEqual(duplicate_class_methods(source, Path("example.py")), [])

    def test_duplicate_methods_in_class_control_flow_are_reported(self):
        source = """
class Example:
    def run(self):
        pass

    if True:
        async def run(self):
            pass
"""
        self.assertEqual(
            len(duplicate_class_methods(source, Path("example.py"))),
            1,
        )

    def test_duplicate_unittest_methods_are_reported(self):
        source = """
class ExampleTests:
    def test_same(self):
        pass

    def test_same(self):
        pass
"""
        duplicates = duplicate_test_definitions(source, Path("example.py"))
        self.assertEqual(len(duplicates), 1)
        self.assertIn("ExampleTests.test_same", duplicates[0])
        self.assertIn("first defined at line 3", duplicates[0])

    def test_duplicate_module_test_functions_are_reported(self):
        source = """
def test_same():
    pass

async def test_same():
    pass
"""
        duplicates = duplicate_test_definitions(source, Path("example.py"))
        self.assertEqual(len(duplicates), 1)
        self.assertIn("module.test_same", duplicates[0])

    def test_unittest_test_method_without_underscore_is_reported(self):
        source = """
class ExampleTests:
    def testSame(self):
        pass

    def testSame(self):
        pass
"""
        duplicates = duplicate_test_definitions(source, Path("example.py"))
        self.assertEqual(len(duplicates), 1)

    def test_same_test_name_in_separate_classes_is_allowed(self):
        source = """
class FirstTests:
    def test_shared_behavior(self):
        pass

class SecondTests:
    def test_shared_behavior(self):
        pass
"""
        self.assertEqual(
            duplicate_test_definitions(source, Path("example.py")),
            [],
        )

    def test_duplicate_definitions_inside_class_control_flow_are_reported(self):
        source = """
class ExampleTests:
    def test_same(self):
        pass

    if True:
        def test_same(self):
            pass
"""
        duplicates = duplicate_test_definitions(source, Path("example.py"))
        self.assertEqual(len(duplicates), 1)

    def test_discovery_includes_nested_suites_and_excludes_snapshots(self):
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            expected = (
                root
                / ".agents"
                / "skills"
                / "example"
                / "tests"
                / "test_nested.py"
            )
            expected.parent.mkdir(parents=True)
            expected.write_text("def test_ok(): pass\n", encoding="utf-8")
            script_test = root / "scripts" / "test_script.py"
            script_test.parent.mkdir()
            script_test.write_text("def test_ok(): pass\n", encoding="utf-8")
            production_script = root / "scripts" / "nested" / "utility.py"
            production_script.parent.mkdir()
            production_script.write_text("class Utility: pass\n", encoding="utf-8")
            ignored = root / ".local" / "snapshot" / "tests" / "test_old.py"
            ignored.parent.mkdir(parents=True)
            ignored.write_text("def test_old(): pass\n", encoding="utf-8")

            modules = find_test_modules(root)
            script_modules = find_script_modules(root)

        self.assertEqual(
            {path.relative_to(root) for path in modules},
            {
                Path(".agents/skills/example/tests/test_nested.py"),
                Path("scripts/test_script.py"),
            },
        )
        self.assertEqual(
            {path.relative_to(root) for path in script_modules},
            {
                Path("scripts/test_script.py"),
                Path("scripts/nested/utility.py"),
            },
        )

    def test_discovery_does_not_follow_symlinked_directories(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "target" / "tests"
            target.mkdir(parents=True)
            (target / "test_linked.py").write_text(
                "def test_unavailable(): pass\n",
                encoding="utf-8",
            )
            alias = root / "linked"
            try:
                alias.symlink_to(target.parent, target_is_directory=True)
            except OSError:
                # Windows may restrict symlink creation; model its detection.
                alias.mkdir()
                original_is_symlink = Path.is_symlink

                def is_link(path):
                    return path == alias or original_is_symlink(path)

                with patch.object(Path, "is_symlink", is_link):
                    discovered = find_test_modules(root)
            else:
                discovered = find_test_modules(root)

        self.assertNotIn(alias / "tests" / "test_linked.py", discovered)

    def test_discovery_skips_directories_that_become_unreadable(self):
        import tempfile
        from unittest.mock import patch

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            blocked = root / "blocked"
            blocked.mkdir()
            (blocked / "test_hidden.py").write_text(
                "def test_hidden(): pass\n",
                encoding="utf-8",
            )
            visible = root / "tests" / "test_visible.py"
            visible.parent.mkdir()
            visible.write_text("def test_visible(): pass\n", encoding="utf-8")
            original_iterdir = Path.iterdir

            def iter_directory(path):
                if path == blocked:
                    raise PermissionError("directory became unreadable")
                return original_iterdir(path)

            with patch.object(Path, "iterdir", iter_directory):
                discovered = find_test_modules(root)

        self.assertEqual(discovered, [visible])


if __name__ == "__main__":
    unittest.main()

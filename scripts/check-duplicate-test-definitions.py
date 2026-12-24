#!/usr/bin/env python3
"""Find duplicate Python definitions that silently replace earlier behavior."""

from __future__ import annotations

import ast
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKIPPED_DIRECTORIES = {
    ".git",
    ".local",
    "__pycache__",
    "build",
    "dist",
    "node_modules",
    "venv",
    ".venv",
}


class TestDefinitionVisitor(ast.NodeVisitor):
    """Track test names in the module and each class namespace separately."""

    def __init__(self, filename: Path) -> None:
        self.filename = filename
        self.scope_stack: list[tuple[str, dict[str, int]]] = [
            ("module", {})
        ]
        self.duplicates: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        parent_name = self.scope_stack[-1][0]
        scope_name = node.name if parent_name == "module" else f"{parent_name}.{node.name}"
        self.scope_stack.append((scope_name, {}))
        for statement in node.body:
            self.visit(statement)
        self.scope_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record_test_definition(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record_test_definition(node)

    def _record_test_definition(
        self, node: ast.FunctionDef | ast.AsyncFunctionDef
    ) -> None:
        scope_name, seen = self.scope_stack[-1]
        test_prefix = "test" if scope_name != "module" else "test_"
        if node.name.startswith(test_prefix):
            if node.name in seen:
                self.duplicates.append(
                    f"{self.filename}:{node.lineno}: duplicate test definition "
                    f"{scope_name}.{node.name} (first defined at line "
                    f"{seen[node.name]})"
                )
            else:
                seen[node.name] = node.lineno

        # Function-local names cannot replace unittest methods or module tests.


class ClassMethodVisitor(ast.NodeVisitor):
    """Track method names in each class namespace, including nested class bodies."""

    def __init__(self, filename: Path) -> None:
        self.filename = filename
        self.class_stack: list[tuple[str, dict[str, int]]] = []
        self.duplicates: list[str] = []

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        if self.class_stack:
            parent_name = self.class_stack[-1][0]
            scope_name = f"{parent_name}.{node.name}"
        else:
            scope_name = node.name
        self.class_stack.append((scope_name, {}))
        for statement in node.body:
            self.visit(statement)
        self.class_stack.pop()

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self._record_method(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        self._record_method(node)

    def _record_method(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        if not self.class_stack:
            return
        scope_name, seen = self.class_stack[-1]
        if node.name in seen:
            self.duplicates.append(
                f"{self.filename}:{node.lineno}: duplicate class method "
                f"{scope_name}.{node.name} (first defined at line "
                f"{seen[node.name]})"
            )
        else:
            seen[node.name] = node.lineno


def duplicate_test_definitions(source: str, filename: Path) -> list[str]:
    tree = ast.parse(source, filename=str(filename))
    visitor = TestDefinitionVisitor(filename)
    visitor.visit(tree)
    return visitor.duplicates


def duplicate_class_methods(source: str, filename: Path) -> list[str]:
    tree = ast.parse(source, filename=str(filename))
    visitor = ClassMethodVisitor(filename)
    visitor.visit(tree)
    return visitor.duplicates


def is_test_module(path: Path) -> bool:
    return (
        "tests" in path.parts
        or path.name.startswith(("test_", "test-"))
        or path.name.endswith("_test.py")
    )


def iter_python_files(root: Path):
    """Walk Python sources without following links or entering skipped folders."""
    pending = [root]
    visited_directories: set[Path] = set()
    while pending:
        directory = pending.pop()
        try:
            resolved_directory = directory.resolve()
        except (OSError, RuntimeError):
            continue
        if resolved_directory in visited_directories:
            continue
        visited_directories.add(resolved_directory)
        try:
            entries = sorted(directory.iterdir(), key=lambda path: path.name)
        except OSError:
            # Match os.walk's default behavior by skipping unreadable folders.
            continue

        for path in entries:
            try:
                junction_check = getattr(path, "is_junction", None)
                if callable(junction_check) and junction_check():
                    continue
                if path.is_symlink():
                    # Preserve file-link inspection while never following linked directories.
                    if path.suffix == ".py" and not path.is_dir():
                        yield path
                    continue
                if path.is_dir():
                    if path.name not in SKIPPED_DIRECTORIES:
                        pending.append(path)
                elif path.suffix == ".py":
                    yield path
            except OSError:
                # Files removed or replaced during traversal are not inspectable.
                continue


def find_test_modules(root: Path) -> list[Path]:
    return sorted(
        path
        for path in iter_python_files(root)
        if is_test_module(path.relative_to(root))
    )


def find_script_modules(root: Path = ROOT) -> list[Path]:
    scripts_root = root / "scripts"
    if not scripts_root.is_dir():
        return []
    return sorted(iter_python_files(scripts_root))


def check_repository(root: Path = ROOT) -> list[str]:
    failures: list[str] = []
    for path in find_test_modules(root):
        relative_path = path.relative_to(root)
        try:
            source = path.read_text(encoding="utf-8")
            failures.extend(duplicate_test_definitions(source, relative_path))
        except (OSError, UnicodeError, SyntaxError) as error:
            failures.append(f"{relative_path}: could not inspect Python test module: {error}")
    for path in find_script_modules(root):
        relative_path = path.relative_to(root)
        try:
            source = path.read_text(encoding="utf-8")
            failures.extend(duplicate_class_methods(source, relative_path))
        except (OSError, UnicodeError, SyntaxError) as error:
            failures.append(f"{relative_path}: could not inspect Python script: {error}")
    return failures


def main() -> int:
    failures = check_repository()
    if failures:
        print("Duplicate Python definitions found:")
        print("\n".join(f"- {failure}" for failure in failures))
        return 1
    print("Python test definitions and script class methods are unique.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""
Scan the repository for typing usage and ensure required imports are present.

The script inspects every ``.py`` file, tracks which names from ``typing`` (and
related modules) are used, and verifies that the corresponding imports exist.
When missing imports are detected, it can update the file in-place by either
extending the existing ``from typing import ...`` statement or injecting a new
one near the top of the module.
"""

from __future__ import annotations

import argparse
import ast
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Sequence

# Typing helpers that we consider valid targets for auto-imports.
TYPING_NAMES = {
    # Core containers
    "Any",
    "Dict",
    "List",
    "Set",
    "Tuple",
    "FrozenSet",
    # Optional / unions
    "Optional",
    "Union",
    "TypeVar",
    "Generic",
    "Literal",
    "Final",
    "ClassVar",
    "Protocol",
    "TypedDict",
    "TypeAlias",
    "TypeGuard",
    "Self",
    "ParamSpec",
    "Concatenate",
    "Annotated",
    # Callable / iterables
    "Callable",
    "Iterable",
    "Iterator",
    "Sequence",
    "MutableSequence",
    "Mapping",
    "MutableMapping",
    "MutableSet",
    "SupportsInt",
    "SupportsFloat",
    "SupportsComplex",
    "SupportsAbs",
    "SupportsRound",
    # Async helpers
    "Awaitable",
    "AsyncIterator",
    "AsyncIterable",
    "Coroutine",
    "Generator",
    "AsyncGenerator",
    # Misc
    "Deque",
    "Counter",
    "ChainMap",
    "DefaultDict",
    "NoReturn",
    "TYPE_CHECKING",
    # Runtime helpers (lowercase)
    "cast",
    "overload",
    "runtime_checkable",
    "NewType",
}

# Names that frequently originate from collections.abc and should be treated as
# satisfied when imported from there.
COLLECTIONS_ABC_NAMES = {
    "Callable",
    "Collection",
    "Container",
    "Iterable",
    "Iterator",
    "Mapping",
    "MutableMapping",
    "MutableSequence",
    "MutableSet",
    "Sequence",
    "Set",
}

# Additional runtime typing helpers that appear outside annotations.
RUNTIME_TYPING_NAMES = {
    "cast",
    "overload",
    "runtime_checkable",
    "TypeVar",
    "NewType",
    "TypedDict",
}

# Folders that should be ignored while scanning the repository.
SKIP_DIR_NAMES = {
    "__pycache__",
    ".git",
    ".idea",
    ".mypy_cache",
    ".pytest_cache",
    ".venv",
    "venv",
    "build",
    "dist",
    "node_modules",
    "site-packages",
}


@dataclass
class FileAnalysis:
    path: Path
    missing: list[str]
    unused: list[str]
    updated_source: str
    original_source: str


class TypingUsageVisitor(ast.NodeVisitor):
    """Collect typing symbols used within annotations or runtime helpers."""

    def __init__(
        self,
        module_aliases: set[str],
        typing_names: set[str],
        runtime_names: set[str],
    ) -> None:
        self.module_aliases = module_aliases
        self.typing_names = typing_names
        self.runtime_names = runtime_names
        self.names: set[str] = set()

    def visit_Name(self, node: ast.Name) -> None:
        if node.id in self.runtime_names:
            self.names.add(node.id)
        self.generic_visit(node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        for decorator in node.decorator_list:
            self._collect_from_expression(decorator)
        self._collect_from_arguments(node.args)
        self._collect_from_annotation(node.returns)
        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        for decorator in node.decorator_list:
            self._collect_from_expression(decorator)
        self._collect_from_arguments(node.args)
        self._collect_from_annotation(node.returns)
        if node.type_comment:
            self._collect_from_type_comment(node.type_comment)
        self.generic_visit(node)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self._collect_from_annotation(node.annotation)
        if node.simple and node.value and isinstance(node.value, ast.Constant):
            # Handles literal type aliases such as: MyType: TypeAlias = "Literal"
            self._collect_from_expression(node.value)
        self.generic_visit(node)

    def visit_Assign(self, node: ast.Assign) -> None:
        if node.type_comment:
            self._collect_from_type_comment(node.type_comment)
        self.generic_visit(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for base in node.bases:
            self._collect_from_expression(base)
        for keyword in node.keywords:
            self._collect_from_expression(keyword.value)
        for decorator in node.decorator_list:
            self._collect_from_expression(decorator)
        self.generic_visit(node)

    def visit_If(self, node: ast.If) -> None:
        self._collect_from_expression(node.test)
        self.generic_visit(node)

    def _collect_from_arguments(self, args: ast.arguments) -> None:
        for arg in (
            list(args.posonlyargs)
            + list(args.args)
            + ([] if args.vararg is None else [args.vararg])
            + list(args.kwonlyargs)
            + ([] if args.kwarg is None else [args.kwarg])
        ):
            if arg is None:
                continue
            self._collect_from_annotation(arg.annotation)
            if arg.type_comment:
                self._collect_from_type_comment(arg.type_comment)

    def _collect_from_type_comment(self, comment: str) -> None:
        try:
            parsed = ast.parse(comment, mode="eval")
        except SyntaxError:
            return
        self._collect_from_expression(parsed.body)

    def _collect_from_annotation(self, node: ast.expr | None) -> None:
        if node is None:
            return
        self._collect_from_expression(node)

    def _collect_from_expression(self, node: ast.AST | None) -> None:
        if node is None:
            return
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            try:
                parsed = ast.parse(node.value, mode="eval")
            except SyntaxError:
                return
            self._collect_from_expression(parsed.body)
            return
        if isinstance(node, ast.Name):
            if node.id in self.typing_names:
                self.names.add(node.id)
            return
        if isinstance(node, ast.Attribute):
            # Skip names accessed via typing module alias (typing.List)
            if isinstance(node.value, ast.Name) and node.value.id in self.module_aliases:
                return
            if node.attr in self.typing_names:
                self.names.add(node.attr)
            self._collect_from_expression(node.value)
            return
        if isinstance(node, ast.Subscript):
            self._collect_from_expression(node.value)
            self._collect_from_expression(getattr(node, "slice", None))
            return
        if isinstance(node, ast.BinOp):
            self._collect_from_expression(node.left)
            self._collect_from_expression(node.right)
            return
        if isinstance(node, ast.UnaryOp):
            self._collect_from_expression(node.operand)
            return
        if isinstance(node, ast.BoolOp):
            for value in node.values:
                self._collect_from_expression(value)
            return
        if isinstance(node, ast.Compare):
            self._collect_from_expression(node.left)
            for comparator in node.comparators:
                self._collect_from_expression(comparator)
            return
        if isinstance(node, ast.Call):
            self._collect_from_expression(node.func)
            for arg in node.args:
                self._collect_from_expression(arg)
            for keyword in node.keywords:
                self._collect_from_expression(keyword.value)
            return
        if isinstance(node, ast.Tuple):
            for elt in node.elts:
                self._collect_from_expression(elt)
            return
        if isinstance(node, ast.List):
            for elt in node.elts:
                self._collect_from_expression(elt)
            return
        if isinstance(node, ast.Dict):
            for key in node.keys:
                self._collect_from_expression(key)
            for value in node.values:
                self._collect_from_expression(value)
            return
        if hasattr(ast, "JoinedStr") and isinstance(node, ast.JoinedStr):
            for value in node.values:
                self._collect_from_expression(value)
            return
        if hasattr(ast, "FormattedValue") and isinstance(node, ast.FormattedValue):
            self._collect_from_expression(node.value)
            return


class TypingAnalyzer:
    """Analyse a Python module and compute missing typing imports."""

    def __init__(self, path: Path, source: str) -> None:
        self.path = path
        self.source = source
        self.tree = ast.parse(source)
        self.import_aliases: set[str] = set()
        self.module_aliases: set[str] = set()
        self.typing_nodes: list[ast.ImportFrom] = []
        self.defined_names: set[str] = set()
        self._collect_imports_and_definitions()
        visitor = TypingUsageVisitor(self.module_aliases, TYPING_NAMES, RUNTIME_TYPING_NAMES)
        visitor.visit(self.tree)
        self.used_names = {name for name in visitor.names if name in TYPING_NAMES}

    def _collect_imports_and_definitions(self) -> None:
        for node in ast.walk(self.tree):
            if isinstance(node, ast.ImportFrom):
                module = node.module or ""
                if module == "typing":
                    if node.level == 0:
                        self.typing_nodes.append(node)
                    for alias in node.names:
                        alias_name = alias.asname or alias.name
                        self.import_aliases.add(alias_name)
                elif module == "typing_extensions":
                    for alias in node.names:
                        alias_name = alias.asname or alias.name
                        self.import_aliases.add(alias_name)
                elif module == "collections.abc":
                    for alias in node.names:
                        alias_name = alias.asname or alias.name
                        # Only treat known typing names as satisfied by collections.abc.
                        if alias.name in COLLECTIONS_ABC_NAMES:
                            self.import_aliases.add(alias_name)
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    module_name = alias.asname or alias.name
                    root_name = module_name.split(".")[0]
                    if alias.name == "typing":
                        self.module_aliases.add(module_name or "typing")
                    elif alias.name == "typing_extensions":
                        self.module_aliases.add(module_name or "typing_extensions")
                    elif alias.name == "collections.abc":
                        self.module_aliases.add(module_name or "collections.abc")
                    else:
                        self.module_aliases.add(root_name)
            elif isinstance(node, ast.ClassDef):
                self.defined_names.add(node.name)
            elif isinstance(node, ast.FunctionDef):
                self.defined_names.add(node.name)
            elif isinstance(node, ast.AsyncFunctionDef):
                self.defined_names.add(node.name)
            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        self.defined_names.add(target.id)
            elif isinstance(node, ast.AnnAssign):
                if isinstance(node.target, ast.Name):
                    self.defined_names.add(node.target.id)

    @property
    def missing(self) -> list[str]:
        missing = []
        for name in sorted(self.used_names):
            if name in self.import_aliases or name in self.defined_names:
                continue
            missing.append(name)
        return missing

    @property
    def unused(self) -> list[str]:
        return sorted(alias for alias in self.import_aliases if alias not in self.used_names)

    def best_typing_import(self) -> ast.ImportFrom | None:
        """Return a top-level typing import node if it exists."""
        top_level = [node for node in self.typing_nodes if node.col_offset == 0]
        if top_level:
            return min(top_level, key=lambda node: node.lineno)
        if self.typing_nodes:
            return min(self.typing_nodes, key=lambda node: node.lineno)
        return None


def iter_python_files(root: Path) -> Iterable[Path]:
    for path in root.rglob("*.py"):
        if any(part in SKIP_DIR_NAMES for part in path.parts):
            continue
        yield path


def render_import_block(
    names: Sequence[str],
    multiline: bool,
    indent: str = "",
) -> list[str]:
    if not names:
        return []
    if multiline or len(names) > 4:
        block = [f"{indent}from typing import ("]
        for name in names:
            block.append(f"{indent}    {name},")
        block.append(f"{indent})")
        return block
    return [f"{indent}from typing import {', '.join(names)}"]


def uses_parentheses(node: ast.ImportFrom, source: str) -> bool:
    segment = ast.get_source_segment(source, node)
    if not segment:
        return False
    after_import = segment.split("import", 1)[-1]
    return "(" in after_import and ")" in after_import


def deduplicate_preserve_order(items: Iterable[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered


def build_alias_strings(node: ast.ImportFrom) -> list[str]:
    alias_strings: list[str] = []
    for alias in node.names:
        if alias.asname:
            alias_strings.append(f"{alias.name} as {alias.asname}")
        else:
            alias_strings.append(alias.name)
    return alias_strings


def replace_import_block(
    source_lines: list[str],
    node: ast.ImportFrom,
    replacement_lines: list[str],
) -> None:
    start = node.lineno - 1
    end = node.end_lineno
    source_lines[start:end] = replacement_lines


def find_insertion_index(lines: list[str], tree: ast.Module) -> int:
    index = 0
    if lines and lines[0].startswith("#!"):
        index += 1
        while index < len(lines) and not lines[index].strip():
            index += 1
    # Skip encoding declaration
    if index < len(lines) and "coding" in lines[index]:
        index += 1
    # Skip module docstring
    if tree.body:
        first = tree.body[0]
        if (
            isinstance(first, ast.Expr)
            and isinstance(first.value, ast.Constant)
            and isinstance(first.value.value, str)
        ):
            index = first.end_lineno
    # Skip blank/comment lines and existing imports
    while index < len(lines):
        stripped = lines[index].strip()
        if not stripped or stripped.startswith("#"):
            index += 1
            continue
        if stripped.startswith("import ") or stripped.startswith("from "):
            index += 1
            continue
        break
    return index


def ensure_trailing_newline(text: str) -> str:
    return text if text.endswith("\n") else f"{text}\n"


def analyse_file(path: Path) -> FileAnalysis | None:
    try:
        source = path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        print(f"[WARN] Skipping non-UTF8 file: {path}")
        return None
    analyzer = TypingAnalyzer(path, source)
    missing = analyzer.missing
    if not missing:
        return None

    lines = source.splitlines()
    node = analyzer.best_typing_import()
    additions = sorted(missing, key=str.lower)
    if node and node.col_offset == 0:
        indent = " " * node.col_offset
        multiline = uses_parentheses(node, source)
        existing_aliases = build_alias_strings(node)
        combined = deduplicate_preserve_order(existing_aliases + additions)
        replacement = render_import_block(combined, multiline, indent)
        replace_import_block(lines, node, replacement)
    else:
        combined = additions
        indent = ""
        multiline = len(combined) > 4
        replacement = render_import_block(combined, multiline, indent)
        tree = analyzer.tree
        insert_at = find_insertion_index(lines, tree)
        needs_blank_line = insert_at < len(lines) and lines[insert_at].strip()
        lines[insert_at:insert_at] = replacement + ([""] if needs_blank_line else [])

    updated = ensure_trailing_newline("\n".join(lines))
    return FileAnalysis(
        path=path,
        missing=additions,
        unused=analyzer.unused,
        updated_source=updated,
        original_source=ensure_trailing_newline(source),
    )


def apply_fixes(analyses: Sequence[FileAnalysis]) -> None:
    for analysis in analyses:
        analysis.path.write_text(analysis.updated_source, encoding="utf-8")
        print(f"[OK] Fixed missing imports in {analysis.path}")


def print_report(analyses: Sequence[FileAnalysis]) -> None:
    print("Missing typing imports detected:")
    for analysis in analyses:
        missing_list = ", ".join(analysis.missing)
        print(f"  - {analysis.path}: {missing_list}")
    print()


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Detect and fix missing typing imports across the repository.",
    )
    parser.add_argument(
        "--apply",
        "-y",
        action="store_true",
        help="apply fixes without prompting for confirmation",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="exit with non-zero status if missing imports are found",
    )
    parser.add_argument(
        "paths",
        nargs="*",
        type=Path,
        help="optional subset of paths to scan (defaults to entire repository)",
    )
    args = parser.parse_args()

    repo_root = Path(__file__).resolve().parents[1]
    targets: list[Path] = []
    if args.paths:
        for path in args.paths:
            resolved = (repo_root / path).resolve() if not path.is_absolute() else path
            if resolved.is_dir():
                targets.extend(iter_python_files(resolved))
            elif resolved.is_file() and resolved.suffix == ".py":
                targets.append(resolved)
    else:
        targets = list(iter_python_files(repo_root))

    analyses: list[FileAnalysis] = []
    for path in sorted(targets):
        result = analyse_file(path)
        if result:
            analyses.append(result)

    if not analyses:
        print("[OK] All typing imports are in good shape.")
        return 0

    print_report(analyses)
    if args.check and not args.apply:
        print("Run with --apply to modify files.")
        return 1

    if not args.apply:
        answer = input("Apply all fixes? [y/N]: ").strip().lower()
        if answer not in {"y", "yes"}:
            print("No changes applied.")
            return 1

    apply_fixes(analyses)
    return 1 if args.check else 0


if __name__ == "__main__":
    raise SystemExit(main())

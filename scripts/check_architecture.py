#!/usr/bin/env python3
"""Fail when a layer of Crate reaches outwards.

Reads the imports of every module instead of searching for text, so a comment
cannot hide or fake a dependency. Also fails when the app needs a package that
does not come with Python, or when a page loads something from the internet.
"""

from __future__ import annotations

import ast
import re
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = "crate"

# Which layers each layer may import. Dependencies point inwards.
MAY_IMPORT = {
    "domain": {"domain"},
    "ports": {"domain", "ports"},
    "application": {"domain", "ports", "application"},
    "infrastructure": {"domain", "ports", "infrastructure"},
    "api": {"domain", "ports", "application", "i18n", "api"},
    "i18n": {"i18n"},
}

# Disk, network, processes and the operating system belong in infrastructure.
OUTSIDE_WORLD = {
    "ctypes", "http", "io", "mmap", "msvcrt", "os", "pathlib", "shutil", "socket",
    "socketserver", "ssl", "subprocess", "tempfile", "urllib", "webbrowser", "winreg",
}  # fmt: skip
FORBIDDEN_MODULES = {
    "domain": OUTSIDE_WORLD | {"concurrent", "logging", "queue", "threading", "time"},
    "ports": OUTSIDE_WORLD,
    "application": OUTSIDE_WORLD,
}

REMOTE = re.compile(r"""https?://(?!www\.w3\.org/)[^\s"'`)]+|["'(]//[a-z0-9]""", re.IGNORECASE)
PAGE_FILES = {".html", ".css", ".js", ".json", ".svg", ".webmanifest"}


def layer_of(module: str) -> str | None:
    """'crate.domain.naming' -> 'domain'. The package itself has no layer."""
    parts = module.split(".")
    return parts[1] if parts[0] == PACKAGE and len(parts) > 1 else None


def imports_of(path: Path, module: str) -> Iterator[tuple[int, str]]:
    """Every module that a file imports, with its line."""
    parents = module.split(".") if path.name == "__init__.py" else module.split(".")[:-1]
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"), str(path))):
        if isinstance(node, ast.Import):
            for name in node.names:
                yield node.lineno, name.name
        elif isinstance(node, ast.ImportFrom):
            base = node.module or ""
            if node.level:
                above = parents[: len(parents) - node.level + 1]
                base = ".".join([*above, base]) if base else ".".join(above)
            # "from crate import ports" names the layer in the second half.
            if base == PACKAGE:
                for name in node.names:
                    yield node.lineno, f"{PACKAGE}.{name.name}"
            else:
                yield node.lineno, base


def python_problems(root: Path) -> list[str]:
    problems = []
    package = root / PACKAGE
    for path in sorted(package.rglob("*.py")):
        relative = path.relative_to(root)
        module = ".".join(relative.with_suffix("").parts).removesuffix(".__init__")
        layer = layer_of(module)
        for line, imported in imports_of(path, module):
            where = f"{relative.as_posix()}:{line}"
            top = imported.split(".")[0]
            if top == PACKAGE:
                target = layer_of(imported)
                allowed = MAY_IMPORT.get(layer or "")
                if allowed is not None and target in MAY_IMPORT and target not in allowed:
                    problems.append(f"{where}: {layer} must not depend on {target}")
            elif top not in sys.stdlib_module_names:
                problems.append(f"{where}: {top} does not come with Python")
            elif top in FORBIDDEN_MODULES.get(layer or "", set()):
                problems.append(f"{where}: {layer} must not use {top}")
    return problems


def page_problems(root: Path) -> list[str]:
    problems = []
    for path in sorted((root / PACKAGE / "static").rglob("*")):
        if path.suffix not in PAGE_FILES:
            continue
        for number, text in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if found := REMOTE.search(text):
                where = f"{path.relative_to(root).as_posix()}:{number}"
                problems.append(f"{where}: the page must not load {found.group(0)}")
    return problems


def main(root: Path = ROOT) -> int:
    problems = python_problems(root) + page_problems(root)
    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        return 1
    print("All architecture boundaries hold.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

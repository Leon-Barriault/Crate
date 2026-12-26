#!/usr/bin/env python3
"""Fail when English and Canadian French disagree.

Checks the message catalogues, the installer, and the user guides. Missing or extra
keys, different placeholders, messages that nothing uses, French punctuation
without a non-breaking space, and guide sections that do not match are failures.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NBSP = "\u00a0"
PLACEHOLDER = re.compile(r"\{(\w+)\}")
MARKER = re.compile(r"<!--\s*section:\s*([a-z0-9-]+)\s*-->")
INSTALLER = re.compile(r"^(en|fr)\.(\w+)=(.*)$", re.MULTILINE)
PLURALS = ("_one", "_other")


def french_punctuation_issues(text: str) -> list[str]:
    """Canadian French wants a non-breaking space before : ? ! and inside « »."""
    issues = []
    for index, char in enumerate(text):
        before = text[index - 1] if index else ""
        after = text[index + 1] if index + 1 < len(text) else ""
        if char in ":?!»":
            # 3:42 is a duration and https:// an address, not a sentence.
            if char == ":" and (before.isdigit() or text.startswith("://", index)):
                continue
            if before != NBSP:
                issues.append(f"{before!r} precedes {char!r}")
        elif char == "«" and after != NBSP:
            issues.append(f"{after!r} follows {char!r}")
    return issues


def compare(english: dict[str, str], french: dict[str, str]) -> list[str]:
    problems = [f"missing in French: {key}" for key in sorted(set(english) - set(french))]
    problems += [f"missing in English: {key}" for key in sorted(set(french) - set(english))]
    for key in sorted(set(english) & set(french)):
        if set(PLACEHOLDER.findall(english[key])) != set(PLACEHOLDER.findall(french[key])):
            problems.append(f"different placeholders: {key}")
        problems += [
            f"French punctuation in {key}: {i}" for i in french_punctuation_issues(french[key])
        ]
    return problems


def unused(keys: set[str], sources: str) -> list[str]:
    """Keys that appear nowhere in the code. A plural is used by its stem."""
    names = {key: key.removesuffix("_one").removesuffix("_other") for key in keys}
    return [
        f"nothing uses: {key}"
        for key, name in sorted(names.items())
        if not re.search(rf"""["'`]{re.escape(name)}["'`]""", sources)
    ]


def catalogue_problems(root: Path) -> list[str]:
    folder = root / "crate" / "messages"
    if not folder.exists():
        return []
    english = json.loads((folder / "en.json").read_text(encoding="utf-8"))
    french = json.loads((folder / "fr.json").read_text(encoding="utf-8"))
    code = [p for p in (root / "crate").rglob("*") if p.suffix in {".py", ".js", ".html"}]
    sources = "\n".join(p.read_text(encoding="utf-8") for p in code)
    return compare(english, french) + unused(set(english), sources)


def installer_problems(root: Path) -> list[str]:
    """The texts that the installer adds to those of Inno Setup."""
    script = root / "packaging" / "windows" / "crate.iss"
    if not script.exists():
        return []
    texts: dict[str, dict[str, str]] = {"en": {}, "fr": {}}
    for language, key, text in INSTALLER.findall(script.read_text(encoding="utf-8-sig")):
        texts[language][key] = text
    return [f"installer: {problem}" for problem in compare(texts["en"], texts["fr"])]


def guide_problems(root: Path) -> list[str]:
    problems = []
    guides = root / "docs" / "user"
    names = {p.name for language in ("en", "fr") for p in (guides / language).glob("*.md")}
    for name in sorted(names):
        sections = []
        for language in ("en", "fr"):
            path = guides / language / name
            if not path.exists():
                problems.append(f"docs/user/{language}/{name} is missing")
                break
            sections.append(MARKER.findall(path.read_text(encoding="utf-8")))
        if len(sections) == 2 and (sections[0] != sections[1] or not sections[0]):
            problems.append(f"{name}: English and French sections do not match")
    return problems


def main(root: Path = ROOT) -> int:
    problems = catalogue_problems(root) + installer_problems(root) + guide_problems(root)
    for problem in problems:
        print(f"FAIL {problem}")
    if problems:
        return 1
    print("English and French agree.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

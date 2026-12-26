"""The guard has to catch what it is there for."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_architecture.py"
spec = importlib.util.spec_from_file_location("check_architecture", SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)


@pytest.fixture
def tree(tmp_path):
    def write(path, text):
        target = tmp_path / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")
        return tmp_path

    (tmp_path / "crate" / "static").mkdir(parents=True)
    return write


@pytest.mark.parametrize(
    ("path", "text", "message"),
    [
        ("crate/domain/a.py", "from crate.application import b", "must not depend on application"),
        (
            "crate/domain/a.py",
            "from ..infrastructure import b",
            "must not depend on infrastructure",
        ),
        ("crate/domain/a.py", "from crate import api", "must not depend on api"),
        ("crate/domain/a.py", "import urllib.request", "must not use urllib"),
        ("crate/application/a.py", "import subprocess", "must not use subprocess"),
        ("crate/infrastructure/a.py", "from crate.api import b", "must not depend on api"),
        ("crate/infrastructure/a.py", "import requests", "does not come with Python"),
    ],
)
def test_a_wrong_import_is_named(tree, path, text, message):
    problems = guard.python_problems(tree(path, text))
    assert len(problems) == 1
    assert message in problems[0]
    assert f"{path}:1" in problems[0]


def test_inward_imports_and_the_composition_root_are_fine(tree):
    tree(
        "crate/application/a.py",
        "import threading\nfrom ..domain import b\nfrom crate import ports",
    )
    tree("crate/infrastructure/a.py", "import http.client\nfrom ..domain.b import c")
    root = tree(
        "crate/factory.py", "from crate.api import a\nfrom crate.infrastructure import a as b"
    )
    assert guard.python_problems(root) == []


def test_a_remote_picture_is_named(tree):
    root = tree("crate/static/index.html", '<img src="https://example.com/a.png">')
    assert "example.com" in guard.page_problems(root)[0]


def test_the_svg_namespace_is_not_a_download(tree):
    root = tree("crate/static/a.js", 'const ns = "http://www.w3.org/2000/svg";')
    assert guard.page_problems(root) == []

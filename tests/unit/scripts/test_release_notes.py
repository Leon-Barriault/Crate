"""Nothing may be published when the tag, the code and the changelog disagree."""

import importlib.util
from pathlib import Path

import pytest

from crate import __version__

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "release_notes.py"
spec = importlib.util.spec_from_file_location("release_notes", SCRIPT)
release = importlib.util.module_from_spec(spec)
spec.loader.exec_module(release)

CHANGELOG = """# Changelog

## [0.2.0] - 2027-01-02

### Added

- Playlists.

## [0.1.0] - 2026-12-30

- The first version.
"""


def test_the_page_has_the_notes_of_its_own_version():
    page = release.page("v0.2.0", "0.2.0", CHANGELOG)
    assert "- Playlists." in page and "first version" not in page
    assert "Crate-Setup-0.2.0-64-bit.exe" in page
    assert "- The first version." in release.page("v0.1.0", "0.1.0", CHANGELOG)


def test_the_version_in_the_code_has_its_notes():
    """Otherwise the tag would stop, after everyone thought that it was ready."""
    changelog = (SCRIPT.parents[1] / "CHANGELOG.md").read_text("utf-8")
    page = release.page(f"v{__version__}", __version__, changelog)
    assert "### Added" in page and "### En français" in page
    assert f"/blob/v{__version__}/docs/user/fr/guide.md" in page


def test_a_paragraph_is_one_line():
    """GitHub shows each line break on the page of a version."""
    notes = (
        "## [1.0.0]\n\nOne\ntwo\n**three**.\n\n- A song\n  and a cover\n  - inside\n- Next\n\n"
        "1. First\n   of all\n2. Then\n\n| a |\n|---|\n\n[AGENTS.md](x)\n[1.0.0]: y\n"
    )
    page = release.page("v1.0.0", "1.0.0", notes)
    assert page.endswith(
        "One two **three**.\n\n- A song and a cover\n  - inside\n- Next\n\n"
        "1. First of all\n2. Then\n\n| a |\n|---|\n\n[AGENTS.md](x)\n[1.0.0]: y\n"
    )
    assert "\n**More info**" not in page


@pytest.mark.parametrize(
    ("tag", "version", "problem"),
    [
        ("v0.2.0", "0.1.0", "the code says 0.1.0"),
        ("0.2.0", "0.2.0", "the code says 0.2.0"),
        ("v0.3.0", "0.3.0", "says nothing about 0.3.0"),
        ("v0.2", "0.2", "says nothing about 0.2"),
    ],
)
def test_a_disagreement_stops_it(tag, version, problem):
    with pytest.raises(SystemExit, match=problem):
        release.page(tag, version, CHANGELOG)

"""Nothing may be published when the tag, the code and the changelog disagree."""

import importlib.util
from pathlib import Path

import pytest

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

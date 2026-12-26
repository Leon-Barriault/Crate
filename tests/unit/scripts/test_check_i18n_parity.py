"""The guard has to catch what it is there for."""

import importlib.util
import json
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "check_i18n_parity.py"
spec = importlib.util.spec_from_file_location("check_i18n_parity", SCRIPT)
guard = importlib.util.module_from_spec(spec)
spec.loader.exec_module(guard)

NBSP = "\u00a0"


@pytest.mark.parametrize(
    ("english", "french", "problem"),
    [
        ({"a": "x"}, {}, "missing in French: a"),
        ({}, {"a": "x"}, "missing in English: a"),
        ({"a": "{n} songs"}, {"a": "des chansons"}, "different placeholders: a"),
        ({"a": "Ready?"}, {"a": "Prêt?"}, "French punctuation in a"),
        ({"a": "Press X"}, {"a": "Appuyez sur « X »"}, "French punctuation in a"),
    ],
)
def test_a_difference_is_named(english, french, problem):
    assert any(problem in found for found in guard.compare(english, french))


def test_correct_french_passes():
    french = {"a": f"Prêt{NBSP}? Durée{NBSP}: 3:42", "b": f"«{NBSP}Copier{NBSP}»"}
    assert guard.compare({"a": "Ready?", "b": "Copy"}, french) == []


def test_a_message_that_nothing_uses_is_named():
    assert guard.unused({"used", "left_over"}, 'text("used")') == ["nothing uses: left_over"]


def test_a_plural_is_used_by_its_stem():
    assert guard.unused({"songs_one", "songs_other"}, 'count("songs", 2)') == []


def test_guides_must_have_the_same_sections(tmp_path):
    for language, section in (("en", "start"), ("fr", "copy")):
        folder = tmp_path / "docs" / "user" / language
        folder.mkdir(parents=True)
        (folder / "guide.md").write_text(f"<!-- section: {section} -->", encoding="utf-8")
    assert guard.guide_problems(tmp_path) == ["guide.md: English and French sections do not match"]


def test_the_catalogues_of_a_small_app(tmp_path):
    folder = tmp_path / "crate" / "messages"
    folder.mkdir(parents=True)
    for language in ("en", "fr"):
        (folder / f"{language}.json").write_text(json.dumps({"hello": "x"}), encoding="utf-8")
    (tmp_path / "crate" / "a.js").write_text('text("hello")', encoding="utf-8")
    assert guard.catalogue_problems(tmp_path) == []


def test_the_installer_speaks_both_languages(tmp_path):
    folder = tmp_path / "packaging" / "windows"
    folder.mkdir(parents=True)
    texts = "en.Hello=Hello\nfr.Hello=Bonjour\nen.Sure=Sure?\nfr.Sure=Certain?\nen.Left=x\n"
    (folder / "crate.iss").write_text(texts, encoding="utf-8-sig")
    missing, spacing = guard.installer_problems(tmp_path)
    assert missing == "installer: missing in French: Left"
    assert spacing.startswith("installer: French punctuation in Sure")

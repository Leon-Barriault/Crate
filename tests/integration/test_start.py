"""Opening Crate, opening it twice, and closing it."""

import json
import threading

import pytest

from crate import __main__ as start
from crate import factory, i18n
from crate.infrastructure import window


@pytest.fixture
def opened(monkeypatch, tmp_path):
    windows = []
    monkeypatch.setenv("CRATE_HOME", str(tmp_path))
    monkeypatch.setenv("CRATE_PLAYERS", str(tmp_path / "player"))
    monkeypatch.setattr(window, "open_window", windows.append)
    monkeypatch.setattr(start, "_write_log", lambda path: None)
    monkeypatch.setattr(factory, "PORT", 0)
    monkeypatch.setattr(start, "build", lambda home: factory.build(home, port=0))
    return windows


def test_a_second_start_brings_back_the_first_window(opened, monkeypatch, tmp_path):
    monkeypatch.setattr(factory, "LOOK_EVERY", 0.05)
    first = threading.Thread(target=start.main)
    first.start()
    running = tmp_path / "running.json"
    for _ in range(200):
        if opened:
            break
        threading.Event().wait(0.02)
    assert start.main() == 0
    assert opened == [opened[0]] * 2
    assert json.loads(running.read_text())["address"] == opened[0]
    first.join(10)  # nobody looks at it, so it closes by itself
    assert not first.is_alive()
    assert not running.exists()


@pytest.mark.parametrize(
    "text",
    [
        "",
        "{}",
        '{"address": "https://evil.example/"}',
        '{"address": "http://127.0.0.1:9/?key=x"}',
        '{"address": 7}',
    ],
)
def test_an_old_note_does_not_stop_a_new_start(tmp_path, text):
    note = tmp_path / "running.json"
    note.write_text(text)
    assert start._already_running(note) is None


def test_a_start_that_fails_is_explained(opened, monkeypatch):
    said = []
    monkeypatch.setattr(window, "say", lambda title, text: said.append(text))

    def broken(home):
        raise RuntimeError("no")

    monkeypatch.setattr(start, "build", broken)
    assert start.main() == 1
    assert "crate.log" in said[0]


def test_the_language_of_a_browser():
    assert i18n.preferred("fr-CA,fr;q=0.9,en;q=0.8") == "fr"
    assert i18n.preferred("de-DE,en;q=0.5") == "en"
    assert i18n.preferred(None) == "en"
    assert i18n.text("fr", "songs_other", n=3) == "3 chansons"
    assert i18n.text("xx", "close") == "Close"

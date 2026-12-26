"""Opening Crate, opening it twice, and closing it."""

import json
import threading

import pytest

from crate import __main__ as start
from crate import factory, i18n
from crate.infrastructure import window
from crate.infrastructure.process import Lock


def wait(question):
    """Not longer than ten seconds, which only a broken Crate needs."""
    for _ in range(500):
        if question():
            return
        threading.Event().wait(0.02)
    raise AssertionError("still waiting")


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
    wait(lambda: opened)
    assert start.main() == 0
    assert opened == [opened[0]] * 2
    assert start._read(tmp_path / start.NOTE)["address"] == opened[0]
    first.join(10)  # nobody looks at it, so it closes by itself
    assert not first.is_alive()
    assert start._read(tmp_path / start.NOTE) == {}


@pytest.fixture
def slow(opened, monkeypatch):
    """Crates that need a moment to open, as they do after an installation."""
    real, crates = start.build, []

    def build(home):
        threading.Event().wait(0.3)
        crates.append(real(home))
        return crates[-1]

    monkeypatch.setattr(start, "build", build)
    return crates


def test_two_starts_at_once_open_one_crate(opened, slow):
    """Someone clicks again, because nothing seems to happen."""
    starts = [threading.Thread(target=start.main) for _ in range(3)]
    for one in starts:
        one.start()
    wait(lambda: len(opened) == 3)
    assert len(slow) == 1
    assert opened == [slow[0].address] * 3
    slow[0].leaving.set()
    for one in starts:
        one.join(10)
        assert not one.is_alive()


def test_the_installer_waits_for_a_crate_that_is_just_opening(opened, slow, monkeypatch, tmp_path):
    first = threading.Thread(target=start.main)
    first.start()

    def is_opening():
        with Lock(tmp_path / start.LOCK) as lock:
            return not lock.take()

    wait(is_opening)
    monkeypatch.setattr("sys.argv", ["Crate.pyw", "--quit"])
    assert start.main() == 0
    first.join(10)
    assert not first.is_alive()
    assert len(slow) == 1


def test_a_crate_that_never_answers_is_not_waited_for_forever(opened, monkeypatch, tmp_path):
    monkeypatch.setattr(start, "PATIENCE", 0.2)
    with Lock(tmp_path / start.LOCK) as stuck:
        assert stuck.take()
        newer, crates = begin(opened, monkeypatch)
        assert opened == [crates[0].address]
        crates[0].leaving.set()
        newer.join(10)
        assert not newer.is_alive()


def begin(opened, monkeypatch):
    """A Crate that runs in the background, as an older version would."""
    monkeypatch.setattr(factory, "LOOK_EVERY", 0.05)
    monkeypatch.setattr(factory, "LEAVE_AFTER", 200)
    crates = []
    real = start.build
    monkeypatch.setattr(start, "build", lambda home: crates.append(real(home)) or crates[-1])
    older = threading.Thread(target=start.main)
    older.start()
    wait(lambda: opened)
    return older, crates


def test_after_an_update_the_new_crate_takes_over(opened, monkeypatch, tmp_path):
    older, crates = begin(opened, monkeypatch)
    monkeypatch.setattr(start, "_code", lambda: "newer")
    newer = threading.Thread(target=start.main)
    newer.start()
    older.join(10)
    assert not older.is_alive()
    wait(lambda: len(opened) == 2)
    assert opened[0] != opened[1]
    assert start._read(tmp_path / start.NOTE)["address"] == opened[1]
    crates[1].leaving.set()
    newer.join(10)
    assert start._read(tmp_path / start.NOTE) == {}


def test_a_crate_from_before_the_lock_is_noticed_too(opened, monkeypatch, tmp_path):
    older = factory.build(tmp_path, port=0)
    older.start()
    note = {"address": older.address, "code": start._code()}
    (tmp_path / start.NOTE).write_text(json.dumps(note))
    assert start.main() == 0
    assert opened == [older.address]
    older.stop()


def test_an_update_waits_until_copying_is_done(opened, monkeypatch):
    older, crates = begin(opened, monkeypatch)
    monkeypatch.setattr(start, "_code", lambda: "newer")
    monkeypatch.setattr(crates[0].queue, "is_busy", lambda: True)
    assert start.main() == 0
    assert opened == [opened[0]] * 2
    crates[0].leaving.set()
    older.join(10)


def test_the_installer_can_ask_crate_to_end(opened, monkeypatch, tmp_path):
    monkeypatch.setattr("sys.argv", ["Crate.pyw", "--quit"])
    monkeypatch.setenv("CRATE_HOME", str(tmp_path / "never used"))
    assert start.main() == 0  # nothing is open
    assert not (tmp_path / "never used").exists()  # and nothing is left behind by asking
    monkeypatch.setenv("CRATE_HOME", str(tmp_path))
    assert start.main() == 0
    assert not (tmp_path / "crate.log").exists()
    monkeypatch.setattr("sys.argv", ["Crate.pyw"])
    open_one, crates = begin(opened, monkeypatch)
    monkeypatch.setattr("sys.argv", ["Crate.pyw", "--quit"])
    monkeypatch.setattr(crates[0].queue, "is_busy", lambda: True)
    assert start.main() == 1  # it is copying
    assert open_one.is_alive()
    monkeypatch.setattr(crates[0].queue, "is_busy", lambda: False)
    assert start.main() == 0
    open_one.join(10)
    assert not open_one.is_alive()
    assert len(opened) == 1


def test_the_code_is_the_same_until_it_changes():
    assert start._code() == start._code()


@pytest.mark.parametrize(
    "text",
    [
        "",
        "{}",
        '{"address": "htt',
        "[]",
        '{"address": "https://evil.example/"}',
        '{"address": "http://127.0.0.1:9/?key=x"}',
        '{"address": 7}',
    ],
)
def test_an_old_note_does_not_stop_a_new_start(tmp_path, text):
    note = tmp_path / start.NOTE
    note.write_text(text)
    with Lock(tmp_path / start.LOCK) as lock:
        assert start._another(note, lock) is None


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

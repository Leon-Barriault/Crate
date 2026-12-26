"""What is remembered, and that a token cannot be read by looking at the file."""

import sys

import pytest

from crate.infrastructure.settings import SettingsFile, data_folder


def test_values_are_there_the_next_time(tmp_path):
    path = tmp_path / "deep" / "settings.json"
    settings = SettingsFile(path)
    settings.put(format="mp3-320", server="s")
    settings.put(server=None)
    again = SettingsFile(path)
    assert again.get("format") == "mp3-320"
    assert again.get("server", "none") == "none"


def test_a_secret_is_not_written_as_it_is(tmp_path):
    path = tmp_path / "settings.json"
    SettingsFile(path).keep_secret("token", "very-secret-token")
    assert "very-secret-token" not in path.read_text(encoding="utf-8")
    assert SettingsFile(path).secret("token") == "very-secret-token"
    SettingsFile(path).keep_secret("token", None)
    assert SettingsFile(path).secret("token") is None


@pytest.mark.parametrize(
    "text", ["", "{", "[]", '{"token_locked": "not base64!"}', '{"token_locked": 5}']
)
def test_a_damaged_file_is_a_fresh_start(tmp_path, text):
    path = tmp_path / "settings.json"
    path.write_text(text, encoding="utf-8")
    settings = SettingsFile(path)
    assert settings.secret("token") is None
    settings.put(format="original")
    assert SettingsFile(path).get("format") == "original"


@pytest.mark.skipif(sys.platform != "win32", reason="Windows does the encryption")
def test_windows_locks_the_token_for_this_user(tmp_path):
    from crate.infrastructure.settings import _lock, _unlock

    locked = _lock(b"token")
    assert b"token" not in locked
    assert _unlock(locked) == b"token"
    with pytest.raises(OSError, match=r".*"):
        _unlock(locked[:-4] + b"\x00\x00\x00\x00")


@pytest.mark.skipif(sys.platform == "win32", reason="Windows uses its own rights")
def test_only_the_owner_can_read_the_file(tmp_path):
    path = tmp_path / "settings.json"
    SettingsFile(path).put(a=1)
    assert path.stat().st_mode & 0o077 == 0


def test_the_folder_can_be_chosen(monkeypatch, tmp_path):
    monkeypatch.setenv("CRATE_HOME", str(tmp_path))
    assert data_folder() == tmp_path

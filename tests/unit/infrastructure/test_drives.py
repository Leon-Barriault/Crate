"""Finding players."""

import sys

import pytest

from crate.infrastructure.drives.folders import FolderDrives


def test_a_folder_is_plugged_in_until_it_is_gone(tmp_path):
    player = tmp_path / "player"
    drives = FolderDrives([player], capacity=1000)
    assert drives.plugged_in() == []
    player.mkdir()
    (player / "song").write_bytes(b"x" * 300)
    (found,) = drives.plugged_in()
    assert (found.id, found.free, found.total) == ("player", 700, 1000)
    assert drives.eject(found)
    assert drives.plugged_in() == []


@pytest.mark.skipif(sys.platform != "win32", reason="needs Windows")
def test_windows_answers_without_a_question_on_the_screen():
    from crate.infrastructure.drives.windows import WindowsDrives

    drives = WindowsDrives()
    assert drives.plugged_in() == drives.plugged_in()
    assert drives._bus("C") is not None

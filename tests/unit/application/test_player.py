"""Which player is in use, and what may be deleted from it."""

import pytest

from crate.application.player import Player
from crate.domain.errors import CrateError, PlayerAway
from crate.domain.music import Album
from crate.domain.shelf import Shelf, ShelfAlbum, ShelfSong
from tests.fakes import FakeDrives, FakeFiles, FakeNews, FakeSettings, at_once, drive


def world(*drives, **settings):
    plugged = FakeDrives(*drives)
    files = FakeFiles(plugged)
    player = Player(plugged, files, FakeSettings(**settings), FakeNews(), at_once)
    return player, plugged, files


def with_album(files, id="p1", unfinished=None):
    shelf = Shelf(unfinished=unfinished)
    shelf.albums["s/1"] = ShelfAlbum(
        "Album", "Band", "Band/Album", songs={"11": ShelfSong("01 A.flac", 9, "original")}
    )
    files.records[id] = shelf.to_dict()
    files.disks[id] = {"Band/Album/01 A.flac": "A", "Band/Album/mine.mp3": "mine"}


def test_the_first_player_is_used():
    player, _, _ = world(drive("p1"), drive("p2"))
    player.look()
    assert player.current.id == "p1"


def test_the_player_of_last_time_is_preferred():
    player, _, _ = world(drive("p1"), drive("p2"), player="p2")
    player.look()
    assert player.current.id == "p2"


def test_a_second_player_does_not_take_over():
    player, drives, _ = world(drive("p2"))
    player.look()
    drives.drives = [drive("p1"), drive("p2")]
    player.look()
    assert player.current.id == "p2"
    player.choose("p1")
    assert player.current.id == "p1"


def test_choosing_a_player_that_left_says_so():
    player, _, _ = world(drive("p1"))
    player.look()
    with pytest.raises(PlayerAway):
        player.choose("p9")


def test_what_is_on_the_player_is_read_when_it_arrives():
    player, drives, files = world()
    with_album(files)
    player.look()
    assert (player.current, player.shelf.albums) == (None, {})
    drives.drives = [drive()]
    player.look()
    assert list(player.shelf.albums) == ["s/1"]
    drives.drives = []
    player.look()
    assert (player.current, player.shelf.albums) == (None, {})


def test_half_a_song_is_removed_when_the_player_is_back():
    player, _, files = world(drive())
    with_album(files, unfinished="Band/Album/02 B.flac")
    files.disks["p1"]["Band/Album/02 B.flac"] = "half"
    player.look()
    assert sorted(files.disks["p1"]) == ["Band/Album/01 A.flac", "Band/Album/mine.mp3"]
    assert files.records["p1"]["unfinished"] is None


def test_a_song_that_was_being_replaced_is_forgotten():
    player, _, files = world(drive())
    with_album(files, unfinished="Band/Album/01 A.flac")
    player.look()
    assert player.shelf.albums == {}


def test_songs_deleted_by_hand_leave_the_record():
    player, _, files = world(drive())
    with_album(files)
    del files.disks["p1"]["Band/Album/01 A.flac"]
    player.look()
    assert player.shelf.albums == {}


def test_removing_an_album_leaves_the_files_of_others():
    player, _, files = world(drive())
    with_album(files)
    player.look()
    player.remove("s/1")
    assert files.disks["p1"] == {"Band/Album/mine.mp3": "mine"}
    assert files.records["p1"]["albums"] == {}


def test_an_album_that_is_being_copied_cannot_be_removed():
    player, _, files = world(drive())
    with_album(files)
    player.look()
    player.busy_with = lambda album_id: album_id == "s/1"
    with pytest.raises(CrateError, match="error_busy"):
        player.remove("s/1")


def test_a_busy_player_is_not_ejected():
    player, drives, _ = world(drive())
    player.look()
    player.busy = lambda: True
    with pytest.raises(CrateError, match="error_busy"):
        player.eject()
    player.busy = lambda: False
    player.eject()
    assert drives.ejected == ["p1"]
    assert player.current is None


def test_recording_a_song_says_what_the_album_looks_like():
    player, _, files = world(drive())
    player.look()
    album = Album("1", "Album", "Band", year=1999, cover="/c", colors=("#111",))
    player.record("s/1", album, "Band/Album", "11", ShelfSong("01 A.flac", 9, "original"))
    entry = files.records["p1"]["albums"]["s/1"]
    assert (entry["cover"], entry["year"], entry["colors"]) == ("/c", 1999, ["#111"])

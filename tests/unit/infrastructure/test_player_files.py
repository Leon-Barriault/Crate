"""Real files in a real folder, and what errors mean for the person."""

import errno
import os
from pathlib import Path

import pytest

from crate.domain.errors import CrateError, NoRoom, PlayerAway, Stopped
from crate.domain.shelf import FoundSong, Shelf, ShelfAlbum, ShelfSong
from crate.infrastructure import player_files
from crate.infrastructure.player_files import PlayerDisk
from crate.infrastructure.sound.maker import LocalPiece
from crate.ports import Drive


@pytest.fixture
def disk():
    return PlayerDisk()


@pytest.fixture
def player(tmp_path):
    (tmp_path / "player" / "Music").mkdir(parents=True)
    return Drive("p", str(tmp_path / "player"), "", "F:", 10**9, 10**9)


@pytest.fixture
def piece(tmp_path):
    path = tmp_path / "ready.song"
    path.write_bytes(os.urandom(2_500_000))
    return LocalPiece(path, 2_500_000)


def never():
    return False


def put(disk, player, piece, path="Band/Album/01 A.flac", stop=never):
    seen = []
    return disk.put(player, piece, path, seen.append, stop), seen


def test_a_song_arrives_whole(disk, player, piece):
    size, seen = put(disk, player, piece)
    there = Path(player.root, "Music", "Band", "Album", "01 A.flac")
    assert there.read_bytes() == piece.path.read_bytes()
    assert size == 2_500_000
    assert seen == sorted(seen)
    assert seen[-1] == 1.0
    assert disk.names(player, "Band/Album") == {"01 A.flac"}


def test_stop_is_noticed_between_two_pieces(disk, player, piece):
    with pytest.raises(Stopped):
        put(disk, player, piece, stop=lambda: True)


@pytest.mark.parametrize("path", ["../evil.flac", "/evil.flac", "a/../../evil.flac", "C:/evil"])
def test_nothing_is_written_outside_the_music_folder(disk, player, piece, path):
    with pytest.raises(CrateError, match="error_unexpected"):
        put(disk, player, piece, path)
    with pytest.raises(CrateError, match="error_unexpected"):
        disk.remove(player, [path])


def test_a_link_that_leads_outside_is_not_followed(disk, player, piece, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    try:
        Path(player.root, "Music", "Band").symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("this computer does not allow links")
    with pytest.raises(CrateError, match="error_unexpected"):
        put(disk, player, piece)
    assert list(outside.iterdir()) == []


def test_a_full_player_is_no_room(disk, player, piece, monkeypatch):
    def full(file):
        raise OSError(errno.ENOSPC, "full")

    monkeypatch.setattr(player_files, "_make_sure", full)
    with pytest.raises(NoRoom) as found:
        put(disk, player, piece)
    assert found.value.missing == 2_500_000


def test_an_error_on_a_player_that_left_means_it_left(disk, player, piece, monkeypatch):
    def pulled_out(file):
        file.close()
        Path(player.root).rename(Path(player.root).with_name("away"))
        raise OSError(errno.EIO, "gone")

    monkeypatch.setattr(player_files, "_make_sure", pulled_out)
    with pytest.raises(PlayerAway):
        put(disk, player, piece)


def test_an_error_on_a_player_that_is_there_is_its_fault(disk, player, piece, monkeypatch):
    def refuse(file):
        raise OSError(errno.EROFS, "locked")

    monkeypatch.setattr(player_files, "_make_sure", refuse)
    monkeypatch.setattr(player_files.time, "sleep", lambda s: None)
    with pytest.raises(CrateError, match="error_player_write"):
        put(disk, player, piece)


def test_lyrics_are_written_as_utf8(disk, player):
    size = disk.put_text(player, "Band/Album/01 A.lrc", "[00:01.00]Été\n")
    there = Path(player.root, "Music", "Band", "Album", "01 A.lrc")
    assert there.read_text(encoding="utf-8") == "[00:01.00]Été\n"
    assert size == len("[00:01.00]Été\n".encode())


def test_removing_takes_empty_folders_along(disk, player, piece):
    put(disk, player, piece)
    put(disk, player, piece, "Band/Other/01 B.flac")
    disk.remove(player, ["Band/Album/01 A.flac"])
    music = Path(player.root, "Music")
    assert not (music / "Band" / "Album").exists()
    assert (music / "Band" / "Other" / "01 B.flac").exists()
    disk.remove(player, ["Band/Other/01 B.flac", "Band/Other/not there.flac"])
    assert list(music.iterdir()) == []


def shelf():
    songs = {"1": ShelfSong("01 Été.flac", 5, "original", "Été")}
    return Shelf({"s/1": ShelfAlbum("Album", "Band", "Band/Album", songs=songs)})


def test_the_record_survives(disk, player):
    disk.save(player, shelf())
    disk.save(player, shelf())  # also when it is already there
    assert disk.shelf(player) == shelf()


def test_a_record_that_was_cut_off_is_replaced_by_the_newer_one(disk, player):
    disk.save(player, shelf())
    record = Path(player.root, "Music", ".crate.json")
    record.rename(record.with_name(".crate.json.new"))
    assert disk.shelf(player) == shelf()
    record.write_text("{ damaged", encoding="utf-8")
    record.with_name(".crate.json.new").unlink()
    assert disk.shelf(player).albums == {}


def test_every_song_is_found_whoever_put_it_there(disk, player, piece):
    put(disk, player, piece, "Band/Album/01 Été.flac")
    music = Path(player.root, "Music")
    (music / "mine.MP3").write_bytes(b"12345")
    (music / "cover.jpg").write_bytes(b"123")
    (music / "Band" / "Album" / "bonus.m4a").write_bytes(b"1")
    assert disk.songs(player) == [
        FoundSong("Band/Album/01 Été.flac", piece.size),
        FoundSong("Band/Album/bonus.m4a", 1),
        FoundSong("mine.MP3", 5),
    ]


def test_a_player_without_a_music_folder_gets_one(disk, tmp_path, piece):
    bare = tmp_path / "bare"
    bare.mkdir()
    player = Drive("p", str(bare), "", "F:", 10**9, 10**9)
    assert disk.shelf(player).albums == {}
    put(disk, player, piece)
    assert [p.name for p in bare.iterdir()] == ["Music"]

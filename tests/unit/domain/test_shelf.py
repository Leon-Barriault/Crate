"""The record of what is on the player, and what it must never allow."""

import pytest

from crate.domain.shelf import Shelf, ShelfAlbum, ShelfSong, is_safe


def shelf():
    songs = {
        "11": ShelfSong("01 A.flac", 100, "original", "A"),
        "12": ShelfSong("02 B.flac", 50, "original", "B"),
    }
    return Shelf({"s/1": ShelfAlbum("Album", "Band", "Band/Album", 2001, songs=songs)})


def test_a_record_survives_the_trip():
    assert Shelf.from_dict(shelf().to_dict()) == shelf()


def test_the_same_song_in_another_format_does_not_count():
    assert shelf().has("s/1", "11", "original")
    assert not shelf().has("s/1", "11", "mp3-320")
    assert not shelf().has("s/2", "11", "original")


def test_forgetting_the_last_song_forgets_the_album():
    record = shelf()
    record.forget("s/1", "11")
    assert record.path("s/1", "12") == "Band/Album/02 B.flac"
    record.forget("s/1", "12")
    assert record.albums == {}


def test_sizes_add_up():
    assert shelf().size == 150


@pytest.mark.parametrize("data", [None, [], "x", {}, {"albums": []}, {"albums": {"1": None}}])
def test_a_damaged_record_is_an_empty_one(data):
    assert Shelf.from_dict(data).albums == {}


@pytest.mark.parametrize(
    "folder", ["../Windows", "/etc", "C:/Windows", "Band/../../x", "a\\..\\b", "", "Band/\x00"]
)
def test_a_record_that_points_outside_is_ignored(folder):
    data = shelf().to_dict()
    data["albums"]["s/1"]["folder"] = folder
    assert Shelf.from_dict(data).albums == {}
    assert not is_safe(folder)


def test_a_song_that_points_outside_is_ignored():
    data = shelf().to_dict()
    data["albums"]["s/1"]["songs"]["11"]["file"] = "../../important.doc"
    assert list(Shelf.from_dict(data).albums["s/1"].songs) == ["12"]


@pytest.mark.parametrize(
    ("file", "title", "number"),
    [
        ("07 Vent.flac", "Vent", "7"),
        ("2-07 Vent.flac", "Vent", "2-7"),
        ("07 7 Years.flac", "7 Years", "7"),
        ("99 Luftballons.flac", "99 Luftballons", ""),
        ("Vent.flac", "Vent", ""),
        ("01 Été.flac", "", "1"),
    ],
)
def test_a_song_knows_its_number(file, title, number):
    assert ShelfSong(file, 1, "original", title).number == number


def test_songs_are_listed_as_the_player_lists_them():
    album = shelf().albums["s/1"]
    album.songs["10"] = ShelfSong("00 Intro.flac", 1, "original", "Intro")
    assert [key for key, _ in album.in_order()] == ["10", "11", "12"]

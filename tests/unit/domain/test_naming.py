"""Names that Windows, FAT32 and a simple player accept."""

import pytest

from crate.domain.music import Album, AlbumPage, Song
from crate.domain.naming import album_folder, clean, song_file, unique


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("Disney: les 50 Plus Belles Chansons", "Disney - les 50 Plus Belles Chansons"),
        ("AC/DC", "AC-DC"),
        ("What's Up?", "What's Up"),
        ('The "Best" of', "The 'Best' of"),
        ("...Baby One More Time", "Baby One More Time"),
        ("Trailing dot.", "Trailing dot"),
        ("  too   many   spaces ", "too many spaces"),
        ("CON", "_CON"),
        ("con.fused", "_con.fused"),
        ("???", "Untitled"),
        ("Été à Québec", "Été à Québec"),
        ("E\u0301te\u0301", "Été"),
        ("line\nbreak\x00", "linebreak"),
        ("..\\..\\Windows", "-..-Windows"),
    ],
)
def test_clean(name, expected):
    assert clean(name) == expected


def test_a_long_name_is_cut_without_a_loose_end():
    name = clean("A" * 58 + " . and more")
    assert len(name) <= 60
    assert not name.endswith((" ", "."))


def page(*songs, **album):
    return AlbumPage(Album("1", "Album", "Band", **album), tuple(songs))


def test_a_song_starts_with_its_number():
    song = Song("1", "Cap au nord", "Band", number=3)
    assert song_file(page(song), song, "flac") == "03 Cap au nord.flac"


def test_several_discs_put_the_disc_first():
    first, second = Song("1", "A", "Band", 1, 1), Song("2", "B", "Band", 1, 2)
    assert song_file(page(first, second), second, "mp3") == "2-01 B.mp3"


def test_a_compilation_says_who_sings():
    song = Song("1", "Libérée, délivrée", "Anaïs Delva", number=4)
    assert song_file(page(song), song, "mp3") == "04 Anaïs Delva - Libérée, délivrée.mp3"


def test_a_song_without_a_number_keeps_its_title():
    song = Song("1", "Hidden", "Band")
    assert song_file(page(song), song, "mp3") == "Hidden.mp3"


def test_two_albums_with_the_same_name_do_not_share_a_folder():
    album = Album("2", "Live", "Band", year=1999)
    assert album_folder(album, set()) == "Band/Live"
    assert album_folder(album, {"Band/Live"}) == "Band/Live (1999)"
    assert album_folder(album, {"BAND/LIVE", "band/live (1999)"}) == "Band/Live (2)"


def test_two_songs_with_the_same_name_do_not_share_a_file():
    assert unique("01 Intro.mp3", {"02 Song.mp3"}) == "01 Intro.mp3"
    assert unique("01 Intro.mp3", {"01 INTRO.mp3"}) == "01 Intro (2).mp3"

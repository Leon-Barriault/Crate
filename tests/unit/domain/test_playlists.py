"""Playlist names, the listing, and the record of playlists on the player."""

from crate.domain.music import Album, Playlist, PlaylistSong, Song
from crate.domain.naming import LISTING, playlist_folder, playlist_listing, playlist_song_file
from crate.domain.shelf import Shelf, ShelfPlaylist, ShelfSong


def test_a_playlist_folder_is_always_under_playlists():
    assert playlist_folder(Playlist("1", "Road trip"), set()) == "Playlists/Road trip"
    taken = {"playlists/road trip"}
    assert playlist_folder(Playlist("1", "Road trip"), taken) == "Playlists/Road trip (2)"


def test_playlist_songs_are_numbered_with_the_artist():
    song = Song("11", "Paper Boats", "The Night Bakers")
    item = PlaylistSong("1", song, Album("120", "Paper Boats", "The Night Bakers"))
    assert playlist_song_file(1, item, "flac") == "01 The Night Bakers - Paper Boats.flac"
    assert playlist_song_file(12, item, "mp3") == "12 The Night Bakers - Paper Boats.mp3"


def test_the_listing_uses_windows_line_ends_and_relative_names():
    line = (198, "Les Goélands", "L’heure bleue", "02 Les Goélands - L’heure bleue.flac")
    text = playlist_listing([line])
    assert text.startswith("#EXTM3U\r\n")
    assert "02 Les Goélands - L’heure bleue.flac\r\n" in text
    assert ":\\" not in text and not text.startswith("/")


def test_a_record_without_playlists_still_loads():
    shelf = Shelf.from_dict({"albums": {}})
    assert shelf.playlists == {}


def test_a_playlist_in_the_record_survives_the_trip():
    songs = {"1": ShelfSong("01 A - Song.flac", 100, "original", "Song")}
    held = ShelfPlaylist("Road trip", "Playlists/Road trip", listing=LISTING, songs=songs)
    record = Shelf(playlists={"s/playlist/9": held})
    again = Shelf.from_dict(record.to_dict())
    assert again.playlists["s/playlist/9"].listing == LISTING
    assert again.path("s/playlist/9", "1") == "Playlists/Road trip/01 A - Song.flac"
    assert "Playlists/Road trip/Playlist.m3u8" in again.paths()

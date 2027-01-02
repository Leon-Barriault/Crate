"""Playlists, from the simulated Plex server to the simulated player."""

from tests.integration.test_music import files


def test_the_library_lists_audio_playlists(page):
    lists = page.get("playlists")
    assert [item["title"] for item in lists] == ["Road trip", "Night roads"]
    assert lists[0]["songs"] == 4 and lists[1]["smart"] is True
    road = page.get("playlist?key=900")
    assert [song["title"] for song in road["songs"]] == [
        "L’heure bleue",
        "Undock",
        "Paper Boats",
        "L’heure bleue",
    ]


def test_a_playlist_is_copied_in_its_own_order(page, player):
    job = page.copy_playlist("900")
    assert job["state"] == "done"
    names = [path for path in files(player) if path.startswith("Playlists/")]
    assert names == [
        "Playlists/Road trip/01 Les Goélands - L’heure bleue.flac",
        "Playlists/Road trip/02 Halden Radio - Undock.flac",
        "Playlists/Road trip/03 The Night Bakers - Paper Boats.mp3",
        "Playlists/Road trip/04 Les Goélands - L’heure bleue.flac",
        "Playlists/Road trip/Playlist.m3u8",
    ]
    listing = (player / "Music" / "Playlists" / "Road trip" / "Playlist.m3u8").read_bytes()
    assert listing.startswith(b"#EXTM3U\r\n")
    contents = page.get("contents")
    assert contents["playlists"][0]["title"] == "Road trip"
    page.post("remove", album=contents["playlists"][0]["id"])
    assert not (player / "Music" / "Playlists").exists()


def test_playlist_songs_get_the_same_lyrics_files(page, player, plex):
    plex.lyrics = {"11002": {"format": "lrc", "timed": True, "body": "[00:01.00]la mer\n"}}
    page.copy_playlist("900")
    folder = player / "Music" / "Playlists" / "Road trip"
    assert (folder / "01 Les Goélands - L’heure bleue.lrc").read_text(encoding="utf-8") == (
        "[00:01.00]la mer\n"
    )
    assert (folder / "04 Les Goélands - L’heure bleue.lrc").exists()
    contents = page.get("contents")
    page.post("remove", album=contents["playlists"][0]["id"])
    assert not folder.exists()


def test_an_album_copy_stays_when_the_playlist_goes(page, player):
    page.copy("110")
    page.copy_playlist("900")
    contents = page.get("contents")
    page.post("remove", album=contents["playlists"][0]["id"])
    assert any(path.startswith("Les Goélands/") for path in files(player))

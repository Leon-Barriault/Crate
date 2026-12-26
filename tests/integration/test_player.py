"""What happens to a player: filling it, emptying it, pulling it out."""

import json
import os

from crate.domain.shelf import Shelf

SLOW = 300_000  # bytes per second. An album then takes longer than any hiccup of the computer.


def record(player):
    return json.loads((player / "Music" / ".crate.json").read_text(encoding="utf-8"))


def look(page):
    page.crate.player.look()
    return page.topic("player")


def test_what_was_there_before_is_counted(page):
    page.wait(lambda: page.topic("player")["others"]["songs"] == 1)


def test_copying_again_copies_nothing(page, plex):
    page.copy("110")
    before = len([r for r in plex.requests if "/library/parts/" in r[1]])
    page.copy("110")
    assert len([r for r in plex.requests if "/library/parts/" in r[1]]) == before == 9


def test_the_record_is_on_the_player(page, player):
    page.copy("110", ["11001"])
    shelf = Shelf.from_dict(record(player))
    (album_id,) = shelf.albums
    assert album_id.endswith("/110")
    assert page.topic("shelf")[album_id]["songs"] == {"11001": "original"}


def test_removing_an_album_leaves_the_rest(page, player):
    page.copy("110")
    page.copy("190", ["19001"])
    (first,) = [k for k in page.topic("shelf") if k.endswith("/110")]
    assert page.post("remove", album=first) == {}
    left = sorted(p.name for p in (player / "Music").iterdir())
    assert left == [".crate.json", "All Rise.mp3", "Halden Radio"]


def test_everything_on_the_player_can_be_seen(page, player):
    (player / "Music" / "Old Tapes").mkdir()
    (player / "Music" / "Old Tapes" / "Side A.mp3").write_bytes(b"1234")
    page.copy("110", ["11003", "11001"])
    page.post("look")
    page.wait(lambda: page.topic("player")["others"] == {"songs": 2, "bytes": 18})
    inside = page.get("contents")
    (album,) = inside["albums"]
    assert (album["title"], album["artist"], album["key"]) == (
        "Grande marée",
        "Les Goélands",
        "110",
    )
    assert [(s["number"], s["title"]) for s in album["songs"]] == [
        ("1", "Marnage"),
        ("3", "Cap au nord"),
    ]
    assert album["size"] == sum(s["size"] for s in album["songs"]) > 0
    loose, tapes = sorted(inside["others"], key=lambda group: group["folder"])
    assert [(s["key"], s["title"]) for s in loose["songs"]] == [("All Rise.mp3", "All Rise")]
    assert (tapes["folder"], tapes["size"]) == ("Old Tapes", 4)


def test_one_song_can_be_removed(page, player, plex):
    page.copy("110", ["11001", "11002"])
    (album_id,) = page.topic("shelf")
    plex.away = True  # the server is not needed for this
    assert page.post("remove", album=album_id, songs=["11001"]) == {}
    assert page.topic("shelf")[album_id]["songs"] == {"11002": "original"}
    left = sorted(p.name for p in (player / "Music").rglob("*") if p.is_file())
    assert left == [".crate.json", "02 L’heure bleue.flac", "All Rise.mp3"]
    assert page.post("remove", album=album_id, songs="11002")["key"] == "error_not_found"
    assert page.post("remove", album=album_id, songs=["11001"])["key"] == "error_not_found"


def test_songs_of_others_can_be_deleted_one_by_one_or_by_folder(page, player, tmp_path):
    music = player / "Music"
    (music / "Old Tapes").mkdir()
    for name in ("Side A.mp3", "Side B.mp3", "Side A.lrc", "Side B.lrc"):
        (music / "Old Tapes" / name).write_bytes(b"1")
    (music / "Old Tapes" / "photo.jpg").write_bytes(b"1")
    (tmp_path / "precious.mp3").write_bytes(b"mine")
    page.copy("110", ["11001"])
    page.post("look")
    page.wait(lambda: page.topic("player")["others"]["songs"] == 3)
    ours = "Les Goélands/Grande marée/01 Marnage.flac"
    for songs in (
        ["../../precious.mp3"],
        [ours],
        ["Old Tapes/photo.jpg"],
        [],
        None,
        "All Rise.mp3",
    ):
        assert page.post("remove-others", songs=songs)["key"] == "error_not_found", songs
    assert page.post("remove-others", songs=["All Rise.mp3"]) == {}
    assert page.post("remove-others", songs=["Old Tapes/Side A.mp3", "Old Tapes/Side B.mp3"]) == {}
    left = sorted(p.relative_to(music).as_posix() for p in music.rglob("*") if p.is_file())
    assert left == [".crate.json", ours, "Old Tapes/photo.jpg"]
    assert page.topic("player")["others"] == {"songs": 0, "bytes": 0}
    assert (tmp_path / "precious.mp3").exists()


def test_a_forged_record_cannot_delete_other_files(page, player, tmp_path):
    precious = tmp_path / "precious.flac"
    precious.write_bytes(b"mine")
    song = {"file": "precious.flac", "size": 4, "format": "original"}
    forged = {"title": "x", "artist": "x", "folder": "../..", "songs": {"1": song}}
    page.copy("110", ["11001"])
    data = record(player)
    data["albums"]["s/666"] = forged
    data["unfinished"] = "../../precious.flac"
    # Windows does not let anyone write into a hidden file. Replacing it works.
    (player / "Music" / "forged").write_text(json.dumps(data))
    os.replace(player / "Music" / "forged", player / "Music" / ".crate.json")
    os.rename(player, player.with_name("away"))
    look(page)
    os.rename(player.with_name("away"), player)
    look(page)
    assert "s/666" not in page.topic("shelf")
    assert page.post("remove", album="s/666")["key"] == "error_not_found"
    assert precious.read_bytes() == b"mine"


def test_a_player_that_is_pulled_out_gets_the_rest_later(page, player, plex):
    plex.bytes_per_second = SLOW
    page.post("copy", album="100")
    page.wait(lambda: page.topic("jobs") and page.topic("jobs")[0]["done"] >= 2)
    away = player.with_name("away")
    os.rename(player, away)
    look(page)
    page.wait(lambda: page.topic("jobs")[0]["state"] == "paused")
    assert page.topic("player")["current"] is None
    plex.bytes_per_second = 0
    os.rename(away, player)
    look(page)
    page.wait(lambda: page.topic("jobs")[0]["state"] == "done")
    songs = sorted((player / "Music/Halden Radio/Low Orbit Lullabies").iterdir())
    assert len(songs) == 13
    sizes = {
        s["file"]: s["size"] for a in record(player)["albums"].values() for s in a["songs"].values()
    }
    assert {p.name: p.stat().st_size for p in songs} == sizes
    assert record(player)["unfinished"] is None


def test_cancel_leaves_whole_songs(page, player, plex):
    plex.bytes_per_second = SLOW
    job = page.post("copy", album="100")["job"]
    page.wait(lambda: page.topic("jobs")[0]["done"] >= 1)
    page.post("cancel", job=job)
    page.wait(lambda: page.topic("jobs") == [], seconds=2)
    there = {p.name for p in (player / "Music/Halden Radio/Low Orbit Lullabies").iterdir()}
    (album,) = record(player)["albums"].values()
    assert there == {song["file"] for song in album["songs"].values()}
    assert 1 <= len(there) < 13


def test_a_full_player_says_how_much_is_missing(start, player, monkeypatch):
    monkeypatch.setenv("CRATE_CAPACITY", "4500000")
    page = start()
    page.sign_in()
    job = page.copy("110")
    assert job["error"]["key"] == "error_no_room"
    assert job["error"]["values"]["bytes"] > 0
    assert not (player / "Music" / "Les Goélands").exists()


def test_eject_and_plug_in_again(page, player):
    page.copy("110", ["11001"])
    assert page.post("eject") == {}
    assert page.topic("player")["current"] is None
    assert page.post("copy", album="110")["key"] == "error_player_away"


def test_a_french_music_folder_is_used(start, player):
    os.rename(player / "Music", player / "MUSIQUE")
    page = start()
    page.sign_in()
    page.copy("110", ["11001"])
    assert (player / "MUSIQUE" / "Les Goélands").is_dir()
    assert not (player / "Music").exists()

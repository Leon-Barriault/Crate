"""From the sign-in to songs that play on the player."""

import json
from pathlib import Path

import pytest
from mutagen.flac import FLAC
from mutagen.id3 import ID3
from mutagen.mp3 import MP3

from tests.simulated_plex import ACCOUNT_TOKEN, FIXTURES, SERVER_TOKEN


def files(player):
    return sorted(
        p.relative_to(player / "Music").as_posix()
        for p in (player / "Music").rglob("*")
        if p.is_file() and not p.name.startswith(".crate")
    )


def test_signing_in_opens_plex_and_finds_the_music(start, plex, opened):
    plex.accept_after = 2
    page = start()
    assert page.topic("status")["state"] == "signed_out"
    page.sign_in()
    assert opened[0].startswith("https://app.plex.tv/auth#?clientID=")
    assert "code=longcode" in opened[0]
    status = page.topic("status")
    assert (status["person"], status["server"], status["library"]) == ("Léon", "Maison", "Music")
    albums = page.get("library")
    assert len(albums) == 12
    assert albums[1]["title"] == "Grande marée"
    assert albums[1]["colors"] == ["#d2d1ab", "#d2be9a", "#185e6d", "#1a5e6c"]


def test_the_second_visit_needs_no_sign_in(start, tmp_path):
    start().sign_in()
    again = start()
    again.wait(lambda: again.topic("status")["state"] == "ready")
    assert len(again.get("library")) == 12


def test_no_token_is_written_in_the_open(page, tmp_path):
    page.copy("110", ["11001"])
    settings = (tmp_path / "home" / "settings.json").read_text()
    seen_by_the_page = json.dumps([page.topic(t) for t in ("status", "player", "shelf", "jobs")])
    seen_by_the_page += json.dumps([page.get("library"), page.get("album?key=110")])
    for token in (ACCOUNT_TOKEN, SERVER_TOKEN):
        assert token not in settings
        assert token not in seen_by_the_page


def test_an_album_page_has_every_song_and_the_quality(page):
    album = page.get("album?key=100")
    assert len(album["songs"]) == 13
    assert album["songs"][0]["title"] == "Undock"
    assert (album["label"], album["quality"]) == ("Night Desk", "FLAC 44.1/16")
    assert set(album["sizes"]) == {"original", "mp3-320", "mp3-192"}


def test_a_long_album_is_not_cut_after_twenty_songs(start, plex):
    long = plex.records[0]
    plex.records = (
        type(long)(**{**vars(long), "songs": tuple(f"Song {n}" for n in range(1, 43))}),
    )
    page = start()
    page.sign_in()
    assert len(page.get("album?key=100")["songs"]) == 42


def test_a_search_finds_songs(page):
    found = page.get("search?q=moon")["songs"]
    assert [song["title"] for song in found] == [
        "Two Moons Over Breakfast",
        "First Moon",
        "Second Moon",
    ]
    assert found[0]["album"]["key"] == "100"


def test_a_cover_is_a_picture(page):
    reply, body = page.ask("GET", "/api/picture?size=320&path=/library/metadata/110/thumb/1")
    assert (reply.status, reply.headers["Content-Type"]) == (200, "image/jpeg")
    assert body[:2] == b"\xff\xd8"


@pytest.mark.parametrize("path", ["/etc/passwd", "http://example.com/a.jpg", "/:/prefs"])
def test_only_covers_can_be_asked_for(page, path):
    reply, _ = page.ask("GET", f"/api/picture?size=320&path={path}")
    assert reply.status == 400


def test_original_files_arrive_with_names_and_cover(page, player):
    job = page.copy("110")
    assert (job["state"], job["error"], job["done"], job["total"]) == ("done", None, 9, 9)
    assert files(player)[:3] == [
        "All Rise.mp3",
        "Les Goélands/Grande marée/01 Marnage.flac",
        "Les Goélands/Grande marée/02 L’heure bleue.flac",
    ]
    song = FLAC(player / "Music/Les Goélands/Grande marée/02 L’heure bleue.flac")
    assert (song["title"], song["album"], song["tracknumber"]) == (
        ["L’heure bleue"],
        ["Grande marée"],
        ["2"],
    )
    assert song.pictures[0].data == (FIXTURES / "covers" / "grande-maree.jpg").read_bytes()
    assert song.info.length == pytest.approx(3.0, abs=0.01)


def test_an_mp3_gets_back_the_names_that_plex_removes(page, player):
    page.copy("120", ["12005"])
    path = player / "Music/The Night Bakers/Paper Boats/05 Who Moved the River.mp3"
    assert ID3(path)["TIT2"].text == ["Who Moved the River?"]
    assert ID3(path)["APIC:"].data[:2] == b"\xff\xd8"
    assert MP3(path).info.length == pytest.approx(3.0, abs=0.1)


def test_a_compilation_names_its_singers(page, player):
    page.copy("210", ["21002"])
    path = player / "Music/Various Artists/Dix minutes au soleil/02 Mirelle & Co. - Limonade.flac"
    song = FLAC(path)
    assert (song["artist"], song["albumartist"]) == (["Mirelle & Co."], ["Various Artists"])


def test_flac_becomes_mp3_when_the_setting_says_so(page, player, plex):
    page.post("settings", format="mp3-320")
    job = page.copy("140", ["14005"])
    assert job["state"] == "done"
    path = player / "Music/Voltage Ouest/Kilowattheure/05 AC-DC.mp3"
    assert ID3(path)["TIT2"].text == ["AC/DC"]
    assert MP3(path).info.bitrate == 320_000
    asked = plex.conversions[0]
    assert asked["path"] == "/library/metadata/14005"
    assert "value=320" in asked["X-Plex-Client-Profile-Extra"]
    page.wait(lambda: asked["session"] in plex.stopped)


def test_other_formats_are_copied_as_they_are(page, player):
    page.copy("170", ["17001"])
    path = player / "Music/The Cartographers/Field Recordings From a Kitchen/01 Kettle.m4a"
    assert path.read_bytes() == (FIXTURES / "sound" / "song.m4a").read_bytes()


def test_a_lost_connection_is_picked_up_where_it_ended(page, player, plex):
    plex.hang_up_after = 30_000
    assert page.copy("110", ["11001"])["state"] == "done"
    path = player / "Music/Les Goélands/Grande marée/01 Marnage.flac"
    assert FLAC(path).info.md5_signature == FLAC(FIXTURES / "sound/song.flac").info.md5_signature


def test_half_a_conversion_is_noticed(page, player, plex):
    plex.seconds = lambda key, number: 6.0  # Plex says 6 seconds, and sends 3
    page.post("settings", format="mp3-320")
    job = page.copy("110", ["11001"])
    assert job["state"] == "failed"
    assert job["songs"]["11001"]["error"]["key"] == "error_incomplete"
    assert files(player) == ["All Rise.mp3"]


def test_a_refused_conversion_says_what_to_do(page, plex):
    plex.refuse_conversions = True
    page.post("settings", format="mp3-192")
    job = page.copy("110", ["11001"])
    assert job["songs"]["11001"]["error"]["key"] == "error_conversion"


def test_nothing_is_left_on_the_computer(page, tmp_path):
    page.copy("110")
    assert list((tmp_path / "home" / "work").iterdir()) == []


def test_a_server_that_goes_away_and_comes_back(page, plex, monkeypatch):
    monkeypatch.setattr("crate.application.session.RETRY_EVERY", 0.1)
    monkeypatch.setattr("crate.infrastructure.plex.server.TRIES", 1)
    monkeypatch.setattr("crate.infrastructure.plex.finder.PATIENCE", 0.5)
    plex.away = True
    assert page.get("album?key=110") == {
        "key": "error_server_away",
        "values": {"name": "Maison"},
    }
    page.wait(lambda: page.topic("status")["state"] == "away")
    assert len(page.get("library")) == 12  # the page keeps what it knew
    plex.away = False
    page.wait(lambda: page.topic("status")["state"] == "ready")


def test_signing_out_forgets_the_account(page, tmp_path):
    page.post("sign-out")
    assert page.topic("status")["state"] == "signed_out"
    settings = json.loads((tmp_path / "home" / "settings.json").read_text())
    assert set(settings) <= {"client", "format", "language", "player"}
    assert Path(tmp_path / "home" / "settings.json").exists()

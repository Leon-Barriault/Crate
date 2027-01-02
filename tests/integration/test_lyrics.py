"""Timed lyrics from the simulated server, written next to the songs."""

TIMED = "[00:01.00]Marnage\n[00:02.50]la mer\n"
PLAIN = "Marnage\nla mer\n"
JSON = (
    '{"MediaContainer":{"Lyrics":[{"Line":['
    '{"Span":[{"text":"Cap au nord","startOffset":1000}]}'
    "]}]}}"
)


def files(player):
    return sorted(p.name for p in (player / "Music").rglob("*") if p.is_file())


def test_timed_lyrics_are_copied_and_plain_ones_are_not(page, player, plex):
    plex.lyrics = {
        "11001": {"format": "lrc", "timed": True, "body": TIMED},
        "11002": {"format": "txt", "timed": False, "body": PLAIN},
        "11003": {
            "format": "lrc",
            "timed": True,
            "provider": "com.plexapp.agents.lyricfind",
            "body": JSON,
            "json": True,
        },
    }
    page.copy("110", ["11001", "11002", "11003"])
    music = player / "Music" / "Les Goélands" / "Grande marée"
    assert (music / "01 Marnage.lrc").read_text(encoding="utf-8") == TIMED
    assert not (music / "02 L’heure bleue.lrc").exists()
    assert (music / "03 Cap au nord.lrc").read_text(encoding="utf-8") == "[00:01.00]Cap au nord\n"


def test_turning_lyrics_on_adds_files_without_copying_again(page, player, plex):
    plex.lyrics = {"11001": {"format": "lrc", "timed": True, "body": TIMED}}
    assert page.post("settings", lyrics=False) == {}
    page.copy("110", ["11001"])
    music = player / "Music" / "Les Goélands" / "Grande marée"
    assert not (music / "01 Marnage.lrc").exists()
    before = len([r for r in plex.requests if "/library/parts/" in r[1]])
    assert page.post("settings", lyrics=True) == {}
    page.wait(lambda: (music / "01 Marnage.lrc").exists())
    assert (music / "01 Marnage.lrc").read_text(encoding="utf-8") == TIMED
    assert len([r for r in plex.requests if "/library/parts/" in r[1]]) == before


def test_removing_a_copied_song_takes_its_lyrics(page, player, plex):
    plex.lyrics = {"11001": {"format": "lrc", "timed": True, "body": TIMED}}
    page.copy("110", ["11001"])
    (album_id,) = page.topic("shelf")
    assert page.post("remove", album=album_id, songs=["11001"]) == {}
    assert files(player) == [".crate.json", "All Rise.mp3"]

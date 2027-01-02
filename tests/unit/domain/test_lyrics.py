"""Names of lyrics files, and which Plex text is timed enough to write."""

from crate.domain.lyrics import beside, from_plex, pick_stream, stream_key, timed


def test_a_lyrics_file_keeps_the_name_of_the_song():
    assert beside("Band/Album/01 Title.flac") == "Band/Album/01 Title.lrc"
    assert beside("Band/Album/1-01 Title.mp3") == "Band/Album/1-01 Title.lrc"


def test_only_timed_lyrics_are_kept():
    assert timed("[00:12.00]Hello\n[00:15.50]world") == "[00:12.00]Hello\n[00:15.50]world\n"
    assert timed("Hello\nworld") is None
    assert timed("   ") is None


def test_plex_json_with_offsets_becomes_lrc():
    body = (
        '{"MediaContainer":{"Lyrics":[{"Line":['
        '{"Span":[{"text":"Hello ","startOffset":12000},{"text":"world","startOffset":12000}]},'
        '{"Span":[{"text":"second line","startOffset":15500}]}'
        "]}]}}"
    )
    assert from_plex(body) == "[00:12.00]Hello world\n[00:15.50]second line\n"


def test_plain_plex_text_is_left_aside():
    assert from_plex("Hello world\nsecond line") is None
    unsynced = '{"MediaContainer":{"Lyrics":[{"Line":[{"Span":[{"text":"no timing"}]}]}]}}'
    assert from_plex(unsynced) is None


def test_a_stream_key_must_stay_on_this_server():
    assert stream_key("/library/streams/12") == "/library/streams/12"
    assert stream_key("/library/streams/12.lrc") == "/library/streams/12.lrc"
    assert stream_key("/library/parts/12") is None
    assert stream_key("/library/streams/../12") is None
    assert stream_key("https://elsewhere/library/streams/12") is None


def test_a_local_timed_stream_is_preferred():
    streams = [
        {"streamType": 2, "codec": "flac"},
        {
            "streamType": 4,
            "format": "txt",
            "key": "/library/streams/1",
            "provider": "com.plexapp.agents.lyricfind",
        },
        {
            "streamType": "4",
            "format": "lrc",
            "timed": "1",
            "key": "/library/streams/2",
            "provider": "com.plexapp.agents.lyricfind",
        },
        {
            "streamType": 4,
            "format": "lrc",
            "timed": 1,
            "key": "/library/streams/3",
            "provider": "com.plexapp.agents.localmedia",
        },
    ]
    assert pick_stream(streams)["key"] == "/library/streams/3"

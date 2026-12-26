"""What Crate writes into a song, read back by a library that is not Crate."""

import hashlib
from io import BytesIO
from pathlib import Path

import pytest
from mutagen.flac import FLAC
from mutagen.id3 import ID3
from mutagen.mp3 import MP3

from crate.domain.errors import CrateError
from crate.domain.music import Tags
from crate.infrastructure.sound import flac, jpeg, mp3

SOUNDS = Path(__file__).resolve().parents[2] / "fixtures" / "sound"
COVER = (SOUNDS.parent / "covers" / "grande-maree.jpg").read_bytes()
TAGS = Tags(
    title="L’heure bleue",
    artist="Les Goélands",
    album="Grande marée",
    album_artist="Les Goélands",
    year=2021,
    genre="Folk",
    number=2,
    numbers=9,
    disc=1,
    discs=2,
    seconds=3.0,
)


@pytest.mark.parametrize("name", ["song.mp3", "variable.mp3", "converted.mp3"])
def test_the_length_of_an_mp3_is_known_without_playing_it(name):
    assert mp3.read(SOUNDS / name).seconds == pytest.approx(3.0, abs=0.1)


def test_an_mp3_that_was_cut_off_is_shorter(tmp_path):
    whole = (SOUNDS / "converted.mp3").read_bytes()
    cut = tmp_path / "cut.mp3"
    cut.write_bytes(whole[: len(whole) // 2])
    assert mp3.read(cut).seconds == pytest.approx(1.5, abs=0.1)


@pytest.mark.parametrize("content", [b"", b"abc", b"\xff" * 5000, b"<html>not found</html>" * 90])
def test_something_else_is_not_an_mp3(tmp_path, content):
    path = tmp_path / "x.mp3"
    path.write_bytes(content)
    with pytest.raises(CrateError, match="error_not_sound"):
        mp3.read(path)


@pytest.mark.parametrize("name", ["song.mp3", "variable.mp3", "converted.mp3"])
def test_the_tag_of_an_mp3_can_be_read_by_others(tmp_path, name):
    target = tmp_path / "out.mp3"
    mp3.write(SOUNDS / name, target, TAGS, COVER)
    tag = ID3(target)
    assert tag.version == (2, 3, 0)
    assert tag["TIT2"].text == ["L’heure bleue"]
    assert tag["TPE1"].text == ["Les Goélands"]
    assert tag["TPE2"].text == ["Les Goélands"]
    assert tag["TALB"].text == ["Grande marée"]
    assert (tag["TRCK"].text, tag["TPOS"].text) == (["2/9"], ["1/2"])
    assert str(tag["TDRC"].text[0]) == "2021"
    assert tag["TCON"].text == ["Folk"]
    assert tag["APIC:"].data == COVER
    assert (tag["APIC:"].mime, tag["APIC:"].type) == ("image/jpeg", 3)
    assert MP3(target).info.length == pytest.approx(3.0, abs=0.1)


def test_the_sound_of_an_mp3_is_not_touched(tmp_path):
    target = tmp_path / "out.mp3"
    mp3.write(SOUNDS / "song.mp3", target, TAGS, COVER)

    def sound(path):
        found = mp3.read(path)
        return hashlib.sha256(path.read_bytes()[found.start : found.end]).digest()

    assert sound(target) == sound(SOUNDS / "song.mp3")


def test_writing_twice_leaves_one_tag(tmp_path):
    first, second = tmp_path / "1.mp3", tmp_path / "2.mp3"
    mp3.write(SOUNDS / "song.mp3", first, TAGS, COVER)
    mp3.write(first, second, TAGS, COVER)
    assert first.read_bytes() == second.read_bytes()


def test_a_song_with_little_to_say_still_gets_a_title(tmp_path):
    target = tmp_path / "out.mp3"
    mp3.write(SOUNDS / "song.mp3", target, Tags("A", "B", "C", "B"), None)
    tag = ID3(target)
    assert tag["TIT2"].text == ["A"]
    assert "TRCK" not in tag
    assert "APIC:" not in tag


def test_a_flac_gets_new_names_and_one_small_cover(tmp_path):
    target = tmp_path / "out.flac"
    seconds = flac.write(SOUNDS / "song.flac", target, TAGS, COVER)
    assert seconds == pytest.approx(3.0, abs=0.01)
    song = FLAC(target)
    assert song["title"] == ["L’heure bleue"]
    assert song["artist"] == ["Les Goélands"]
    assert song["albumartist"] == ["Les Goélands"]
    assert song["album"] == ["Grande marée"]
    assert (song["tracknumber"], song["tracktotal"]) == (["2"], ["9"])
    assert (song["discnumber"], song["disctotal"]) == (["1"], ["2"])
    assert (song["date"], song["genre"]) == (["2021"], ["Folk"])
    assert song["replaygain_track_gain"] == ["-3.20 dB"]  # loudness is worth keeping
    assert len(song.pictures) == 1
    picture = song.pictures[0]
    assert (picture.data, picture.type, picture.mime) == (COVER, 3, "image/jpeg")
    assert (picture.width, picture.height) == (400, 400)


def test_the_sound_of_a_flac_is_not_touched(tmp_path):
    target = tmp_path / "out.flac"
    flac.write(SOUNDS / "song.flac", target, TAGS, None)

    def sound(path):
        data = path.read_bytes()
        at, last = 4, False
        while not last:
            last = bool(data[at] & 0x80)
            at += 4 + int.from_bytes(data[at + 1 : at + 4], "big")
        return data[at:]

    assert sound(target) == sound(SOUNDS / "song.flac")
    assert FLAC(target).info.md5_signature == FLAC(SOUNDS / "song.flac").info.md5_signature


def test_a_flac_behind_an_id3_tag_is_understood(tmp_path):
    odd, target = tmp_path / "odd.flac", tmp_path / "out.flac"
    odd.write_bytes(mp3.id3(TAGS, COVER, 3) + (SOUNDS / "song.flac").read_bytes())
    flac.write(odd, target, TAGS, None)
    assert FLAC(target)["title"] == ["L’heure bleue"]
    assert target.read_bytes()[:4] == b"fLaC"


@pytest.mark.parametrize("content", [b"", b"fLaC", b"fLaC\x80\x00\x00\x00", b"not a flac at all"])
def test_something_else_is_not_a_flac(tmp_path, content):
    path = tmp_path / "x.flac"
    path.write_bytes(content)
    with pytest.raises(CrateError, match="error_not_sound"):
        flac.write(path, tmp_path / "out.flac", TAGS, None)


def test_a_cover_says_what_it_is():
    assert jpeg.read(COVER) == jpeg.Jpeg(400, 400, False)
    other = (SOUNDS.parent / "covers" / "progressive.jpg").read_bytes()
    assert jpeg.read(other) == jpeg.Jpeg(60, 40, True)
    assert jpeg.read(b"\x89PNG....") is None
    assert jpeg.read(b"\xff\xd8\xff") is None
    assert BytesIO(COVER).read(2) == b"\xff\xd8"

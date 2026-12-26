"""Making a song with ffmpeg on this computer, or with the server without it."""

import shutil
from pathlib import Path

import pytest
from mutagen.id3 import ID3

from crate.domain.errors import CrateError, Stopped
from crate.domain.formats import Recipe
from crate.domain.music import Song, SoundFile, Tags
from crate.infrastructure.sound import ffmpeg
from crate.infrastructure.sound.maker import Workshop

SOUNDS = Path(__file__).resolve().parents[2] / "fixtures" / "sound"
TAGS = Tags("Title", "Band", "Album", "Band", number=1)
SONG = Song("1", "Title", "Band", 1, 1, 3.0)
FLAC = SoundFile("/f", "flac", "flac")
needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg is not installed")


class Server:
    """Hands out files, and converts by handing out another file."""

    def __init__(self, sound="song.flac"):
        self.sound, self.converted = sound, 0

    def fetch(self, source, target, progress, stop):
        shutil.copyfile(SOUNDS / self.sound, target)
        progress(1.0)

    def convert(self, song, source, kbps, target, progress, stop):
        self.converted += 1
        shutil.copyfile(SOUNDS / "converted.mp3", target)


def make(workshop, server, recipe, stop=lambda: False):
    seen = []
    piece = workshop.make(server, SONG, recipe, TAGS, None, seen.append, stop)
    return piece, seen


@needs_ffmpeg
def test_ffmpeg_is_used_when_it_is_there(tmp_path):
    server = Server()
    piece, seen = make(Workshop(tmp_path, ffmpeg.find()), server, Recipe(FLAC, 192, "mp3", 1))
    assert server.converted == 0
    assert ID3(piece.path)["TIT2"].text == ["Title"]
    assert seen[-1] == 1.0
    piece.discard()
    assert list(tmp_path.iterdir()) == []


@needs_ffmpeg
def test_the_server_helps_when_ffmpeg_cannot(tmp_path):
    server = Server(sound="../music.txt")
    (SOUNDS.parent / "music.txt").write_text("this is not sound", encoding="utf-8")
    try:
        make(Workshop(tmp_path, ffmpeg.find()), server, Recipe(FLAC, 320, "mp3", 1))
    finally:
        (SOUNDS.parent / "music.txt").unlink()
    assert server.converted == 1


@needs_ffmpeg
def test_ffmpeg_stops_when_asked(tmp_path):
    with pytest.raises(Stopped):
        ffmpeg.convert(
            ffmpeg.find(), SOUNDS / "song.flac", tmp_path / "x.mp3", 320, 3.0,
            lambda part: None, lambda: True,
        )  # fmt: skip


def test_without_ffmpeg_the_server_converts(tmp_path):
    server = Server()
    piece, _ = make(Workshop(tmp_path), server, Recipe(FLAC, 320, "mp3", 1))
    assert server.converted == 1
    assert piece.size == piece.path.stat().st_size


def test_a_damaged_original_leaves_nothing_behind(tmp_path):
    with pytest.raises(CrateError, match="error_not_sound"):
        make(Workshop(tmp_path), Server("song.m4a"), Recipe(FLAC, None, "flac", 1))
    assert list(tmp_path.iterdir()) == []


def test_a_full_computer_says_so(tmp_path):
    class Full(Server):
        def fetch(self, *args):
            raise OSError(28, "no space")

    with pytest.raises(CrateError, match="error_computer_disk"):
        make(Workshop(tmp_path), Full(), Recipe(FLAC, None, "flac", 1))


def test_what_a_crash_left_behind_is_cleared(tmp_path):
    (tmp_path / "old.song").write_bytes(b"x")
    (tmp_path / "keep.txt").write_bytes(b"x")
    Workshop(tmp_path)
    assert [p.name for p in tmp_path.iterdir()] == ["keep.txt"]

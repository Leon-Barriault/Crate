"""What lands on the player: the original file, or an MP3."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from .music import Song, SoundFile

# Room for the names and the cover that Crate writes into each song.
TAG_ROOM = 80_000


class Format(StrEnum):
    ORIGINAL = "original"  # the default, by owner decision
    MP3_320 = "mp3-320"
    MP3_192 = "mp3-192"

    @property
    def kbps(self) -> int | None:
        return None if self is Format.ORIGINAL else int(self.value.split("-")[1])

    @classmethod
    def read(cls, text: str | None) -> Format:
        """The format with that name, or the default for anything unknown."""
        return cls(text) if text in {f.value for f in cls} else cls.ORIGINAL


@dataclass(frozen=True)
class Recipe:
    """What has to happen to one song before it goes on the player."""

    source: SoundFile
    kbps: int | None  # convert to MP3 at this rate, or None to keep the sound
    extension: str
    size: int  # an estimate, for the room left and for the progress


def recipe_for(song: Song, wanted: Format) -> Recipe | None:
    """How to make this song, or None when the server has no file for it."""
    if not song.files:
        return None
    limit = wanted.kbps
    if limit is None:
        source = song.files[0]
        return Recipe(source, None, source.container, _size_of(source, song) + TAG_ROOM)

    # An MP3 that is small enough stays as it is: converting twice only loses.
    ready = [f for f in song.files if f.codec == "mp3" and (limit >= 320 or f.kbps <= limit * 1.1)]
    if ready:
        source = max(ready, key=lambda f: f.kbps)
        return Recipe(source, None, "mp3", _size_of(source, song) + TAG_ROOM)
    source = song.files[0]
    return Recipe(source, limit, "mp3", int(song.seconds * limit * 125) + TAG_ROOM)


def _size_of(source: SoundFile, song: Song) -> int:
    return source.size or int(song.seconds * (source.kbps or 900) * 125)

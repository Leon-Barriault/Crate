"""MP3 files: writing the tag, and checking that the sound is complete.

Crate never decodes sound. It walks from frame to frame, which is enough to know
how long the file plays, and it writes the ID3 tag that players sort by. Plex
removes that tag from the files it sends, so it is always written new.
"""

from __future__ import annotations

import mmap
import os
import shutil
from dataclasses import dataclass
from pathlib import Path

from ...domain.errors import CrateError
from ...domain.music import Tags

_KBPS_1 = (32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320)
_KBPS_2 = (8, 16, 24, 32, 40, 48, 56, 64, 80, 96, 112, 128, 144, 160)
_RATES = {3: (44100, 48000, 32000), 2: (22050, 24000, 16000), 0: (11025, 12000, 8000)}


@dataclass(frozen=True)
class _Frame:
    size: int
    samples: int
    rate: int


def _every_frame() -> dict[int, _Frame]:
    """All valid Layer III headers, by their second and third byte."""
    frames = {}
    for version, rates in _RATES.items():
        first = version == 3
        for i, kbps in enumerate(_KBPS_1 if first else _KBPS_2, 1):
            for j, rate in enumerate(rates):
                for padding in (0, 1):
                    head = (0xE2 | version << 3) << 8 | i << 4 | j << 2 | padding << 1
                    size = (144_000 if first else 72_000) * kbps // rate + padding
                    frames[head] = _Frame(size, 1152 if first else 576, rate)
    return frames


_FRAMES = _every_frame()


@dataclass(frozen=True)
class Sound:
    """Where the sound is in the file, and how long it plays."""

    start: int
    end: int
    seconds: float


def read(path: Path) -> Sound:
    """Walk through an MP3. Raises when there is no MP3 sound in it."""
    if path.stat().st_size < 4:
        raise CrateError("error_not_sound")
    with path.open("rb") as file, mmap.mmap(file.fileno(), 0, access=mmap.ACCESS_READ) as data:
        start, end = _without_tags(data)
        at = _first_frame(data, start, end)
        if at is None:
            raise CrateError("error_not_sound")
        start, seconds = at, 0.0
        while (frame := _frame(data, at, end)) is not None or at < end - 4:
            if frame is None:
                # Something that is not sound in the middle: go to the next
                # place where two frames follow each other.
                following = _first_frame(data, at + 1, end)
                if following is None:
                    break
                at = following
                continue
            if at + frame.size > end:
                break
            seconds += frame.samples / frame.rate
            at += frame.size
        return Sound(start, end, seconds)


def _frame(data: mmap.mmap, at: int, end: int) -> _Frame | None:
    if at + 4 > end or data[at] != 0xFF:
        return None
    # The bits left out say "protected" and "private". They change nothing here.
    return _FRAMES.get((data[at + 1] & 0xFE) << 8 | (data[at + 2] & 0xFE))


def _first_frame(data: mmap.mmap, at: int, end: int) -> int | None:
    while (at := data.find(b"\xff", at, end)) >= 0:
        frame = _frame(data, at, end)
        if frame and (at + frame.size >= end or _frame(data, at + frame.size, end)):
            return at
        at += 1
    return None


def _without_tags(data: mmap.mmap) -> tuple[int, int]:
    """The part of the file between the tags of other programs."""
    start, end = 0, len(data)
    while data[start : start + 3] == b"ID3" and start + 10 <= end:
        size = 0
        for byte in data[start + 6 : start + 10]:
            size = size << 7 | byte & 0x7F
        start += 10 + size + (10 if data[start + 5] & 0x10 else 0)
    if end - start >= 128 and data[end - 128 : end - 125] == b"TAG":
        end -= 128
    if end - start >= 32 and data[end - 32 : end - 24] == b"APETAGEX":
        size = int.from_bytes(data[end - 20 : end - 16], "little")
        has_header = data[end - 9] & 0x80
        end -= size + (32 if has_header else 0)
    return min(start, len(data)), max(start, end)


def write(source: Path, target: Path, tags: Tags, cover: bytes | None) -> float:
    """The same sound with a new tag. Returns how many seconds it plays."""
    sound = read(source)
    with source.open("rb") as reading, target.open("wb") as writing:
        writing.write(id3(tags, cover, sound.seconds))
        reading.seek(sound.start)
        left = sound.end - sound.start
        while left > 0 and (chunk := reading.read(min(left, 1 << 20))):
            writing.write(chunk)
            left -= len(chunk)
    return sound.seconds


def id3(tags: Tags, cover: bytes | None, seconds: float) -> bytes:
    """An ID3v2.3 tag: the version that every player reads."""

    def of(part: int | None, whole: int | None) -> str | None:
        if part is None:
            return None
        return f"{part}/{whole}" if whole else str(part)

    texts = {
        "TIT2": tags.title,
        "TPE1": tags.artist,
        "TPE2": tags.album_artist,
        "TALB": tags.album,
        "TRCK": of(tags.number, tags.numbers),
        "TPOS": of(tags.disc, tags.discs),
        "TYER": tags.year,
        "TCON": tags.genre,
        # A converted file has no other place that says how long it is.
        "TLEN": round(seconds * 1000),
    }
    body = b"".join(_text(name, str(text)) for name, text in texts.items() if text)
    if cover:
        body += _part("APIC", b"\x00image/jpeg\x00\x03\x00" + cover)
    size = bytes(len(body) >> shift & 0x7F for shift in (21, 14, 7, 0))
    return b"ID3\x03\x00\x00" + size + body


def _text(name: str, text: str) -> bytes:
    # Anything but plain ASCII goes in UTF-16. Simple players read the other
    # encodings with the alphabet of the country they were made for.
    if text.isascii():
        return _part(name, b"\x00" + text.encode("ascii"))
    return _part(name, b"\x01\xff\xfe" + text.encode("utf-16-le"))


def _part(name: str, content: bytes) -> bytes:
    return name.encode("ascii") + len(content).to_bytes(4, "big") + b"\x00\x00" + content


def copy_untouched(source: Path, target: Path) -> None:
    """For formats whose tags Crate does not write."""
    try:
        os.replace(source, target)
    except OSError:
        shutil.copyfile(source, target)

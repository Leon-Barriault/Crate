"""FLAC files: new names and a cover, in front of the same sound.

A FLAC file is a row of labelled blocks, then the sound. Crate replaces the
blocks for names and pictures, keeps the technical ones, and copies the sound
as it is. A cover of several megabytes, which many files carry, makes simple
players slow or silent, so it is replaced by the small one.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from ...domain.errors import CrateError
from ...domain.music import Tags
from . import jpeg

STREAMINFO, PADDING, NAMES, PICTURE = 0, 1, 4, 6
LARGEST_BLOCK = (1 << 24) - 1


def write(source: Path, target: Path, tags: Tags, cover: bytes | None) -> float:
    """The same sound with new names. Returns how many seconds it plays."""
    with source.open("rb") as reading, target.open("wb") as writing:
        _skip_id3(reading)
        if reading.read(4) != b"fLaC":
            raise CrateError("error_not_sound")
        kept, loudness, last = [], [], False
        while not last:
            head = reading.read(4)
            if len(head) < 4:
                raise CrateError("error_not_sound")
            last, kind = bool(head[0] & 0x80), head[0] & 0x7F
            content = reading.read(int.from_bytes(head[1:], "big"))
            if kind == NAMES:
                loudness = [t for t in _names(content) if t.upper().startswith("REPLAYGAIN_")]
            elif kind not in {PADDING, PICTURE}:
                kept.append((kind, content))
        if not kept or kept[0][0] != STREAMINFO or len(kept[0][1]) < 18:
            raise CrateError("error_not_sound")

        blocks = [*kept, (NAMES, _write_names(tags, loudness))]
        if cover and len(picture := _picture(cover)) <= LARGEST_BLOCK:
            blocks.append((PICTURE, picture))
        writing.write(b"fLaC")
        for position, (kind, content) in enumerate(blocks, 1):
            final = 0x80 if position == len(blocks) else 0
            writing.write(bytes([kind | final]) + len(content).to_bytes(3, "big") + content)
        shutil.copyfileobj(reading, writing, 1 << 20)
    return _seconds(kept[0][1])


def _skip_id3(file) -> None:
    head = file.read(10)
    at = 0
    if head[:3] == b"ID3" and len(head) == 10:
        size = 0
        for byte in head[6:10]:
            size = size << 7 | byte & 0x7F
        at = 10 + size
    file.seek(at)


def _seconds(info: bytes) -> float:
    rate = int.from_bytes(info[10:13], "big") >> 4
    samples = int.from_bytes(info[13:18], "big") & 0xF_FFFF_FFFF
    return samples / rate if rate else 0.0


def _names(content: bytes) -> list[str]:
    """The texts in a names block. A damaged block has none."""
    try:
        at = 4 + int.from_bytes(content[:4], "little")
        count = int.from_bytes(content[at : at + 4], "little")
        at += 4
        texts = []
        for _ in range(min(count, 10_000)):
            size = int.from_bytes(content[at : at + 4], "little")
            texts.append(content[at + 4 : at + 4 + size].decode("utf-8"))
            at += 4 + size
    except UnicodeDecodeError:
        return []
    return texts


def _write_names(tags: Tags, loudness: list[str]) -> bytes:
    values = {
        "TITLE": tags.title,
        "ARTIST": tags.artist,
        "ALBUM": tags.album,
        "ALBUMARTIST": tags.album_artist,
        "DATE": tags.year,
        "GENRE": tags.genre,
        "TRACKNUMBER": tags.number,
        "TRACKTOTAL": tags.numbers,
        "DISCNUMBER": tags.disc,
        "DISCTOTAL": tags.discs,
    }
    texts = [f"{name}={value}" for name, value in values.items() if value] + loudness
    lines = [text.encode("utf-8") for text in texts]
    maker = b"Crate"
    return (
        len(maker).to_bytes(4, "little")
        + maker
        + len(lines).to_bytes(4, "little")
        + b"".join(len(line).to_bytes(4, "little") + line for line in lines)
    )


def _picture(cover: bytes) -> bytes:
    kind = b"image/jpeg"
    shape = jpeg.read(cover)
    width, height = (shape.width, shape.height) if shape else (0, 0)
    numbers = (width, height, 24, 0, len(cover))
    return (
        (3).to_bytes(4, "big")  # front cover
        + len(kind).to_bytes(4, "big")
        + kind
        + (0).to_bytes(4, "big")  # no description
        + b"".join(number.to_bytes(4, "big") for number in numbers)
        + cover
    )

"""The few facts about a JPEG picture that a cover needs."""

from __future__ import annotations

from dataclasses import dataclass

_WITHOUT_LENGTH = {0x01, *range(0xD0, 0xD9)}
_FRAMES = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


@dataclass(frozen=True)
class Jpeg:
    width: int
    height: int
    progressive: bool  # simple players often show nothing for these


def read(data: bytes) -> Jpeg | None:
    """What kind of JPEG this is, or None when it is something else."""
    if data[:2] != b"\xff\xd8":
        return None
    at = 2
    while at + 9 < len(data):
        if data[at] != 0xFF:
            return None
        kind = data[at + 1]
        if kind == 0xFF:  # padding
            at += 1
        elif kind in _WITHOUT_LENGTH:
            at += 2
        elif kind in _FRAMES:
            height = int.from_bytes(data[at + 5 : at + 7], "big")
            width = int.from_bytes(data[at + 7 : at + 9], "big")
            return Jpeg(width, height, kind in {0xC2, 0xC6, 0xCA, 0xCE})
        else:
            at += 2 + int.from_bytes(data[at + 2 : at + 4], "big")
    return None

"""Lyrics files that sit next to a song, and the timed text that belongs in them."""

from __future__ import annotations

import json
import re

_STAMP = re.compile(r"\[\d{1,3}:\d{2}(?:[.:]\d{1,3})?\]")


def beside(path: str) -> str:
    """'Band/Album/01 Title.flac' becomes 'Band/Album/01 Title.lrc'."""
    return f"{path.rpartition('.')[0]}.lrc"


def timed(text: str) -> str | None:
    """The lyrics, when they have timestamps a player can follow."""
    cleaned = text.replace("\r\n", "\n").replace("\r", "\n").strip()
    if not cleaned or not _STAMP.search(cleaned):
        return None
    return cleaned + "\n"


def from_plex(body: str) -> str | None:
    """Timed LRC from a Plex lyric stream: raw LRC, or the JSON of lines."""
    text = body.strip()
    if not text:
        return None
    if text[0] == "{":
        converted = _from_json(text)
        return timed(converted) if converted else None
    return timed(text)


def stream_key(key: object) -> str | None:
    """A lyrics address is used only when it is a stream of this server."""
    if not isinstance(key, str):
        return None
    if not key.startswith("/library/streams/"):
        return None
    rest = key.removeprefix("/library/streams/")
    if not rest or "/" in rest or ".." in rest:
        return None
    name, dot, extension = rest.partition(".")
    if not name.isalnum() or (dot and not extension.isalnum()):
        return None
    return key


def pick_stream(streams: list[dict]) -> dict | None:
    """A timed stream, local first, then any other Plex already has."""
    lyric = [s for s in streams if _is_lyric(s) and stream_key(s.get("key"))]
    timed_ones = [s for s in lyric if _looks_timed(s)]
    pool = timed_ones or lyric
    local = [s for s in pool if "localmedia" in str(s.get("provider") or "")]
    chosen = (local or pool or [None])[0]
    return chosen


def _is_lyric(stream: dict) -> bool:
    try:
        return int(stream.get("streamType")) == 4
    except (TypeError, ValueError):
        return False


def _looks_timed(stream: dict) -> bool:
    timed_flag = stream.get("timed")
    if timed_flag in {1, "1", "true"}:
        return True
    return str(stream.get("format") or stream.get("codec") or "").lower() == "lrc"


def _from_json(text: str) -> str | None:
    try:
        lyrics = json.loads(text)["MediaContainer"]["Lyrics"]
    except (ValueError, KeyError, TypeError):
        return None
    if not isinstance(lyrics, list):
        return None
    lines = []
    for block in lyrics:
        for line in block.get("Line") or [] if isinstance(block, dict) else []:
            written = _json_line(line)
            if written is None:
                return None
            lines.append(written)
    return "\n".join(lines) if lines else None


def _json_line(line: object) -> str | None:
    if not isinstance(line, dict):
        return None
    spans = line.get("Span") or []
    if not isinstance(spans, list) or not spans:
        return None
    start = spans[0].get("startOffset") if isinstance(spans[0], dict) else None
    if start is None:
        return None
    try:
        milliseconds = int(start)
    except (TypeError, ValueError):
        return None
    words = "".join(str(span.get("text") or "") for span in spans if isinstance(span, dict))
    minutes, rest = divmod(max(milliseconds, 0), 60_000)
    seconds, thousandths = divmod(rest, 1_000)
    return f"[{minutes:02d}:{seconds:02d}.{thousandths // 10:02d}]{words}"

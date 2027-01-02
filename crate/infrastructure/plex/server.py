"""One Plex Media Server: its library, its covers, and its files."""

from __future__ import annotations

import http.client
import json
import logging
import re
import time
import uuid
from collections.abc import Iterator
from pathlib import Path
from urllib.parse import quote, urlencode

from ...domain.errors import CrateError, NotSignedIn, ServerAway, Stopped
from ...domain.lyrics import from_plex, pick_stream, stream_key
from ...domain.music import (
    Album,
    AlbumPage,
    Found,
    Library,
    Playlist,
    PlaylistPage,
    PlaylistSong,
    Song,
    SoundFile,
)
from ...ports import Progress, ServerCard, Stop
from .http import Client, Reply
from .identity import Identity

log = logging.getLogger(__name__)

ARTIST, ALBUM, PLAYLIST = "8", "9", "15"
_PLAYLIST_PICTURE = re.compile(r"^/playlists/\d+/composite(?:/\d+)?$")
PAGE = 500  # items per request; without it Plex sends only the first 20
CHUNK = 256 * 1024
TRIES = 5

# Plex converts only to a target that the client describes. Without this line it
# answers 400, "No conversion profile found for protocol http".
MP3_TARGET = (
    "add-transcode-target(type=musicProfile&context=streaming&protocol=http"
    "&container=mp3&audioCodec=mp3)"
    "+add-limitation(scope=musicCodec&scopeName=mp3&type=upperBound"
    "&name=audio.bitrate&value={kbps}&isRequired=false)"
)


class PlexServer:
    def __init__(self, client: Client, identity: Identity, card: ServerCard, address: str) -> None:
        self._client, self._identity = client, identity
        self._token, self._address = card.token, address.rstrip("/")
        self.id, self.name = card.id, card.name

    # ---- the library

    def libraries(self) -> list[Library]:
        found = self._container("/library/sections").get("Directory") or []
        return [
            Library(str(item["key"]), str(item.get("title") or "Music"))
            for item in found
            if item.get("type") == "artist"
        ]

    def albums(self, library: str) -> list[Album]:
        path = f"/library/sections/{quote(library, safe='')}/all"
        return [_album(item) for item in self._items(path, {"type": ALBUM})]

    def album(self, key: str) -> AlbumPage:
        path = f"/library/metadata/{quote(key, safe='')}"
        details = (self._container(path).get("Metadata") or [None])[0]
        if details is None:
            raise CrateError("error_not_found")
        songs = tuple(_song(item) for item in self._items(f"{path}/children", {}))
        genres = details.get("Genre") or []
        return AlbumPage(
            album=_album(details),
            songs=songs,
            label=str(details.get("studio") or ""),
            genre=str(genres[0].get("tag") or "") if genres else "",
            quality=self._quality(songs),
        )

    def playlists(self) -> list[Playlist]:
        query = {"playlistType": "audio", "type": PLAYLIST}
        return [_playlist(item) for item in self._items("/playlists", query)]

    def playlist(self, key: str) -> PlaylistPage:
        path = f"/playlists/{quote(key, safe='')}"
        details = (self._container(path).get("Metadata") or [None])[0]
        if details is None or details.get("playlistType") not in {None, "audio"}:
            raise CrateError("error_not_found")
        songs = []
        for place, item in enumerate(self._items(f"{path}/items", {}), 1):
            if item.get("type") not in {None, "track"}:
                continue
            songs.append(
                PlaylistSong(
                    item=str(item.get("playlistItemID") or f"{place}:{item.get('ratingKey')}"),
                    song=_song(item),
                    album=_album_of(item),
                    library=str(item.get("librarySectionID") or ""),
                )
            )
        found = _playlist(details)
        return PlaylistPage(playlist=found, songs=tuple(songs))

    def search(self, library: str, words: str) -> Found:
        """Songs. Albums and artists are already on the page, so it finds those."""
        query = {"query": words, "sectionId": library, "limit": "30"}
        hubs = self._container("/hubs/search", query).get("Hub") or []
        items = [i for hub in hubs if hub.get("type") == "track" for i in hub.get("Metadata") or []]
        return Found([(_song(item), _album_of(item)) for item in items])

    def picture(self, path: str, size: int) -> bytes | None:
        """A square JPEG of a cover. None when there is none."""
        if not path.startswith("/library/") and not _PLAYLIST_PICTURE.match(path):
            return None  # only pictures of the library, whatever the page asks
        query = {
            "url": path,
            "width": str(size),
            "height": str(size),
            "minSize": "1",
            "upscale": "0",
            "format": "jpeg",
        }
        with self._get("/photo/:/transcode", query) as reply:
            body = reply.read()
            return body if reply.status == 200 and body else None

    def lyrics(self, song: Song) -> str | None:
        """Timed lyrics Plex already has for this song. None when there are none."""
        try:
            details = self._container(f"/library/metadata/{quote(song.key, safe='')}")
            streams = [
                stream
                for media in details["Metadata"][0].get("Media") or []
                for part in media.get("Part") or []
                for stream in part.get("Stream") or []
            ]
        except (CrateError, KeyError, IndexError, TypeError):
            return None
        chosen = pick_stream(streams)
        key = stream_key(chosen.get("key") if chosen else None)
        if key is None:
            return None
        try:
            with self._get(key, {}, {}, 20) as reply:
                body = reply.read()
                if reply.status != 200 or not body:
                    return None
        except (OSError, http.client.HTTPException, CrateError):
            return None
        try:
            text = body.decode("utf-8")
        except UnicodeDecodeError:
            text = body.decode("utf-8", "replace")
        return from_plex(text)

    def _quality(self, songs: tuple[Song, ...]) -> str:
        """'FLAC 44.1/16'. The list of songs does not say it, the song does."""
        if not songs or not songs[0].files:
            return ""
        first = songs[0].files[0]
        name = first.codec.upper()
        if first.codec in {"mp3", "aac", "ogg", "vorbis", "opus", "wmav2"}:
            return f"{name} {first.kbps}" if first.kbps else name
        try:
            details = self._container(f"/library/metadata/{quote(songs[0].key, safe='')}")
            streams = details["Metadata"][0]["Media"][0]["Part"][0]["Stream"]
            sound = next(s for s in streams if s.get("streamType") == 2)
            rate, depth = sound["samplingRate"] / 1000, sound.get("bitDepth")
        except (KeyError, IndexError, StopIteration, TypeError):
            return name
        return f"{name} {rate:g}/{depth}" if depth else f"{name} {rate:g}"

    # ---- the files

    def fetch(self, source: SoundFile, target: Path, progress: Progress, stop: Stop) -> None:
        """The file as it is on the server. Goes on where a lost connection ended."""
        got, failures = 0, 0
        with target.open("wb") as file:
            while True:
                more = {"Range": f"bytes={got}-"} if got else {}
                try:
                    with self._get(source.part, {"download": "1"}, more, 30) as reply:
                        if reply.status == 200 and got:
                            got = 0  # the server starts over, and so do we
                            file.seek(0)
                            file.truncate()
                        elif reply.status not in {200, 206}:
                            raise _refusal(reply.status)
                        length = reply.headers.get("Content-Length")
                        whole = got + int(length) if length else None
                        while chunk := reply.read(CHUNK):
                            if stop():
                                raise Stopped
                            file.write(chunk)
                            got += len(chunk)
                            progress(min(got / (whole or source.size or got), 1.0))
                        if whole is not None and got < whole:
                            raise ConnectionError("the file ended early")
                    return
                except (OSError, http.client.HTTPException) as error:
                    failures += 1
                    log.info("download interrupted after %d bytes: %s", got, type(error).__name__)
                    if failures >= TRIES:
                        raise ServerAway(self.name) from None
                    _pause(failures, stop)

    def convert(
        self, song: Song, source: SoundFile, kbps: int, target: Path, progress: Progress, stop: Stop
    ) -> None:
        """An MP3 made by the server.

        The server says yes first ("decision") and only then sends the sound. It
        cannot continue a conversion, so a lost connection starts it again.
        """
        expected = max(int(song.seconds * kbps * 125), 1)
        failures = 0
        while True:
            session = str(uuid.uuid4())
            query = self._conversion(song, source, kbps, session)
            try:
                self._decide(query)
                with (
                    target.open("wb") as file,
                    self._get("/music/:/transcode/universal/start.mp3", query, {}, 60) as reply,
                ):
                    if reply.status != 200:
                        raise _refusal(reply.status)
                    got = 0
                    while chunk := reply.read(CHUNK):
                        if stop():
                            raise Stopped
                        file.write(chunk)
                        got += len(chunk)
                        progress(min(got / expected, 1.0))
                return
            except (OSError, http.client.HTTPException) as error:
                failures += 1
                log.info("conversion interrupted: %s", type(error).__name__)
                if failures >= TRIES:
                    raise ServerAway(self.name) from None
                _pause(failures, stop)
            finally:
                self._stop_converting(session)

    def _conversion(self, song: Song, source: SoundFile, kbps: int, session: str) -> dict:
        about = self._identity.headers()
        about.pop("Accept")
        return about | {
            "path": f"/library/metadata/{song.key}",
            "mediaIndex": str(source.position),
            "partIndex": "0",
            "protocol": "http",
            "offset": "0",
            "fastSeek": "1",
            "directPlay": "0",
            "directStream": "0",
            "musicBitrate": str(kbps),
            "session": session,
            "X-Plex-Session-Identifier": session,
            "X-Plex-Client-Profile-Name": "generic",
            "X-Plex-Client-Profile-Extra": MP3_TARGET.format(kbps=kbps),
        }

    def _decide(self, query: dict) -> None:
        with self._get("/music/:/transcode/universal/decision", query, {}, 30) as reply:
            body, status = reply.read(), reply.status
        if status != 200:
            raise _refusal(status)
        try:
            answer = json.loads(body)["MediaContainer"]
        except (ValueError, KeyError, TypeError):
            return
        # 1000 to 1999 is yes. Everything above says why not.
        code = answer.get("generalDecisionCode")
        if isinstance(code, int) and code >= 2000:
            log.warning("no conversion: %s %s", code, answer.get("generalDecisionText"))
            raise CrateError("error_conversion")

    def _stop_converting(self, session: str) -> None:
        """Tidy up. The server would do it later by itself."""
        try:
            with self._get(
                "/video/:/transcode/universal/stop", {"session": session}, {}, 5
            ) as reply:
                reply.read()
        except (OSError, http.client.HTTPException, CrateError):
            log.debug("the conversion had already ended")

    # ---- asking

    def _items(self, path: str, query: dict) -> Iterator[dict]:
        start = 0
        while True:
            page = self._container(path, query, start)
            items = page.get("Metadata") or []
            yield from items
            start += len(items)
            total = page.get("totalSize", page.get("size", 0))
            if not items or start >= int(total or 0):
                return

    def _container(self, path: str, query: dict | None = None, start: int = 0) -> dict:
        page = {"X-Plex-Container-Start": str(start), "X-Plex-Container-Size": str(PAGE)}
        try:
            with self._get(path, query or {}, page, 30) as reply:
                body = reply.read()
                if reply.status != 200:
                    raise _refusal(reply.status)
            return json.loads(body)["MediaContainer"]
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError) as error:
            log.info("%s: no usable answer to %s (%s)", self.name, path, type(error).__name__)
            raise ServerAway(self.name) from None

    def _get(self, path: str, query: dict, more: dict | None = None, timeout: float = 20) -> Reply:
        address = f"{self._address}{path}"
        if query:
            address += ("&" if "?" in path else "?") + urlencode(query, quote_via=quote)
        headers = self._identity.headers(self._token) | (more or {})
        reply = self._client.request("GET", address, headers, timeout)
        if reply.status == 401:
            with reply:
                reply.read()
            raise NotSignedIn
        return reply


def _refusal(status: int) -> CrateError:
    if status == 404:
        return CrateError("error_no_file")
    if status == 403:
        return CrateError("error_not_allowed")
    if status == 400:
        return CrateError("error_conversion")
    return CrateError("error_server_said", status=status)


def _pause(failures: int, stop: Stop) -> None:
    """Wait a little longer each time, without making Cancel wait."""
    until = time.monotonic() + min(2 ** (failures - 1), 8) / 2
    while time.monotonic() < until:
        if stop():
            raise Stopped
        time.sleep(0.05)


def _number(value: object) -> int | None:
    try:
        return int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _colors(item: dict) -> tuple[str, ...]:
    """The four corners that Plex took from the cover."""
    corners = item.get("UltraBlurColors")
    if isinstance(corners, list):
        corners = corners[0] if corners else None
    if not isinstance(corners, dict):
        return ()
    names = ("topLeft", "topRight", "bottomLeft", "bottomRight")
    found = tuple(str(corners.get(name) or "").lstrip("#").lower() for name in names)
    valid = all(len(c) == 6 and set(c) <= set("0123456789abcdef") for c in found)
    return tuple(f"#{c}" for c in found) if valid else ()


def _playlist(item: dict) -> Playlist:
    smart = item.get("smart")
    return Playlist(
        key=str(item["ratingKey"]),
        title=str(item.get("title") or ""),
        cover=str(item.get("composite") or item.get("thumb") or ""),
        added=_number(item.get("addedAt")) or 0,
        songs=_number(item.get("leafCount")) or 0,
        smart=smart in (True, 1, "1"),
        colors=_colors(item),
    )


def _album(item: dict) -> Album:
    return Album(
        key=str(item["ratingKey"]),
        title=str(item.get("title") or ""),
        title_sort=str(item.get("titleSort") or ""),
        artist=str(item.get("parentTitle") or ""),
        artist_key=str(item.get("parentRatingKey") or ""),
        artist_cover=str(item.get("parentThumb") or ""),
        year=_number(item.get("year")),
        cover=str(item.get("thumb") or ""),
        added=_number(item.get("addedAt")) or 0,
        colors=_colors(item),
    )


def _album_of(song: dict) -> Album:
    return Album(
        key=str(song.get("parentRatingKey") or ""),
        title=str(song.get("parentTitle") or ""),
        artist=str(song.get("grandparentTitle") or ""),
        cover=str(song.get("parentThumb") or song.get("thumb") or ""),
        year=_number(song.get("parentYear")),
    )


def _song(item: dict) -> Song:
    files = []
    for position, media in enumerate(item.get("Media") or []):
        parts = media.get("Part") or []
        if not parts or not parts[0].get("key"):
            continue
        container = str(parts[0].get("container") or media.get("container") or "").lower()
        files.append(
            SoundFile(
                part=str(parts[0]["key"]),
                codec=str(media.get("audioCodec") or container).lower(),
                container=_extension(container, str(parts[0].get("file") or "")),
                kbps=_number(media.get("bitrate")) or 0,
                size=_number(parts[0].get("size")) or 0,
                position=position,
            )
        )
    return Song(
        key=str(item["ratingKey"]),
        title=str(item.get("title") or ""),
        artist=str(item.get("originalTitle") or item.get("grandparentTitle") or ""),
        number=_number(item.get("index")),
        disc=_number(item.get("parentIndex")) or 1,
        seconds=(_number(item.get("duration")) or 0) / 1000,
        files=tuple(files),
    )


def _extension(container: str, file: str) -> str:
    """The player goes by the file extension. Plex calls an .m4a file 'mp4'."""
    own = file.replace("\\", "/").rpartition("/")[2].rpartition(".")[2].lower()
    if own.isalnum() and 2 <= len(own) <= 4:
        return own
    return container if container.isalnum() else "bin"

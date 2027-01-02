"""A Plex server and a plex.tv that exist only for the tests.

It repeats what was learned about the real ones, above all where they surprise:

- without a page size, a list ends after 20 items;
- a conversion is refused until a decision was asked for, and unless the request
  describes an MP3 target;
- an MP3 file arrives without its ID3 tag, so it is shorter than announced;
- the account lists addresses that do not answer, or that belong to someone else.

It can also be told to hang up, to send half a conversion, or to go away.
"""

from __future__ import annotations

import json
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from tests.music import RECORDS, SINGERS, Record

FIXTURES = Path(__file__).parent / "fixtures"
PLAYLISTS = (
    {
        "ratingKey": "900",
        "title": "Road trip",
        "smart": False,
        "songs": (("110", 2), ("100", 1), ("120", 4), ("110", 2)),
    },
    {
        "ratingKey": "910",
        "title": "Night roads",
        "smart": True,
        "songs": (("200", 1), ("190", 2), ("180", 3)),
    },
)
ACCOUNT_TOKEN = "account-token-0001"
SERVER_TOKEN = "server-token-0002"
MACHINE = "machine-0003"
CODECS = {".flac": ("flac", 236), ".mp3": ("mp3", 192), ".m4a": ("aac", 128)}


@dataclass
class Plex:
    """The dials of the simulation, and what it noticed."""

    records: tuple[Record, ...] = RECORDS
    name: str = "Maison"
    libraries: tuple[tuple[str, str], ...] = (("3", "Music"),)
    seconds: Callable[[str, int], float] = lambda key, number: 3.0
    accept_after: int = 0  # how many times the app has to ask before the person says yes
    away: bool = False  # the server does not answer; plex.tv still does
    hang_up_after: int | None = None  # bytes of the next file, once
    cut_conversions: int = 0  # how many conversions end in the middle
    refuse_conversions: bool = False
    bytes_per_second: float = 0
    requests: list[tuple[str, str]] = field(default_factory=list)
    trouble: list[str] = field(default_factory=list)  # what the app should not do
    conversions: list[dict] = field(default_factory=list)
    stopped: list[str] = field(default_factory=list)
    lyrics: dict[str, dict] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self._asked = 0
        self._decided: set[str] = set()
        self._lock = threading.Lock()
        self.server = _Server(("127.0.0.1", 0), _Handler)
        self.server.plex = self
        # Another device that today has an address the server had yesterday.
        self.stranger = _Server(("127.0.0.1", 0), _Stranger)
        self.stranger.plex = self
        for server in (self.server, self.stranger):
            threading.Thread(target=server.serve_forever, args=(0.02,), daemon=True).start()

    @property
    def address(self) -> str:
        return f"http://127.0.0.1:{self.server.server_address[1]}"

    def close(self) -> None:
        for server in (self.server, self.stranger):
            server.shutdown()
            server.server_close()

    # ---- plex.tv

    def cloud(self, method: str, path: str, query: dict, headers) -> tuple[int, object]:
        if not headers.get("X-Plex-Client-Identifier"):
            return 400, {"errors": [{"code": 1000}]}
        if method == "POST" and path == "/api/v2/pins":
            return 201, {"id": 4242, "code": "longcode", "authToken": None}
        if path == "/api/v2/pins/4242":
            self._asked += 1
            yes = self._asked > self.accept_after
            return 200, {"id": 4242, "authToken": ACCOUNT_TOKEN if yes else None}
        if headers.get("X-Plex-Token") != ACCOUNT_TOKEN:
            return 401, {"errors": [{"code": 1001}]}
        if path == "/api/v2/user":
            return 200, {"username": "leon", "friendlyName": "Léon"}
        if path == "/api/v2/users/signout":
            return 204, None
        if path == "/api/v2/resources":
            return 200, [
                {"name": "TV", "clientIdentifier": "tv", "provides": "player", "connections": []},
                {
                    "name": self.name,
                    "clientIdentifier": MACHINE,
                    "provides": "server",
                    "owned": True,
                    "accessToken": SERVER_TOKEN,
                    "connections": [
                        self._connection(self.server.server_address[1], local=False),
                        self._connection(self.stranger.server_address[1], local=True),
                        self._connection(9, local=True),  # nobody is there
                    ],
                },
            ]
        return 404, None

    @staticmethod
    def _connection(port: int, local: bool) -> dict:
        uri = f"http://127.0.0.1:{port}"
        return {"uri": uri, "address": "127.0.0.1", "port": port, "local": local, "relay": False}

    # ---- the server at home

    def playlist(self, item: dict) -> dict:
        return {
            "ratingKey": item["ratingKey"],
            "type": "playlist",
            "playlistType": "audio",
            "title": item["title"],
            "smart": item["smart"],
            "leafCount": len(item["songs"]),
            "composite": f"/playlists/{item['ratingKey']}/composite/1700000000",
            "addedAt": 1_800_000_100,
            "key": f"/playlists/{item['ratingKey']}/items",
        }

    def album(self, record: Record) -> dict:
        corners = ("topLeft", "topRight", "bottomLeft", "bottomRight")
        return {
            "ratingKey": record.key,
            "type": "album",
            "title": record.title,
            "parentTitle": record.artist,
            "parentRatingKey": f"artist-{record.artist.casefold().replace(' ', '-')}",
            "studio": record.label,
            "year": record.year,
            "thumb": f"/library/metadata/{record.key}/thumb/1700000000",
            "addedAt": 1_800_000_000 - int(record.key),
            "Genre": [{"tag": record.genre}],
            "UltraBlurColors": dict(zip(corners, record.colors, strict=True)),
        }

    def song(self, record: Record, number: int, detailed: bool = False) -> dict:
        source = FIXTURES / "sound" / record.sound
        codec, kbps = CODECS[source.suffix]
        key = f"{record.key}{number:02d}"
        part = {
            "id": int(key),
            "key": f"/library/parts/{key}/1700000000/file{source.suffix}",
            "file": f"D:\\Music\\{number:02d}{source.suffix}",
            "container": "mp4" if source.suffix == ".m4a" else source.suffix[1:],
            "size": source.stat().st_size,
        }
        if detailed:
            part["Stream"] = [{"streamType": 2, "samplingRate": 44100, "bitDepth": 16}]
            words = self.lyrics.get(key)
            if words:
                part["Stream"].append(
                    {
                        "id": int(key) + 50_000,
                        "key": f"/library/streams/{int(key) + 50_000}",
                        "streamType": 4,
                        "codec": words.get("format", "lrc"),
                        "format": words.get("format", "lrc"),
                        "timed": 1 if words.get("timed", True) else 0,
                        "provider": words.get("provider", "com.plexapp.agents.localmedia"),
                    }
                )
        song = {
            "ratingKey": key,
            "type": "track",
            "title": record.songs[number - 1],
            "index": number,
            "parentIndex": 1,
            "duration": int(self.seconds(record.key, number) * 1000),
            "parentRatingKey": record.key,
            "parentTitle": record.title,
            "parentThumb": f"/library/metadata/{record.key}/thumb/1700000000",
            "grandparentTitle": record.artist,
            "Media": [{"audioCodec": codec, "bitrate": kbps, "Part": [part]}],
        }
        if record.key in SINGERS:
            song["originalTitle"] = SINGERS[record.key][number - 1]
        return song

    def find(self, key: str) -> tuple[Record, int] | None:
        for record in self.records:
            if key == record.key:
                return record, 0
            rest = key.removeprefix(record.key)
            if key.startswith(record.key) and len(rest) == 2 and 0 < int(rest) <= len(record.songs):
                return record, int(rest)
        return None

    def library(self, path: str, query: dict, start: int, size: int) -> dict | None:
        def page(items: list[dict]) -> dict:
            shown = items[start : start + size]
            return {"size": len(shown), "totalSize": len(items), "Metadata": shown}

        if path == "/library/sections":
            music = [{"key": k, "type": "artist", "title": t} for k, t in self.libraries]
            return {"Directory": [{"key": "1", "type": "movie", "title": "Films"}, *music]}
        if path.startswith("/library/sections/") and query.get("type") == "9":
            return page([self.album(record) for record in self.records])
        if path == "/playlists":
            if query.get("playlistType") not in {None, "audio"}:
                return page([])
            return page([self.playlist(item) for item in PLAYLISTS])
        if path.startswith("/playlists/"):
            key, _, more = path.removeprefix("/playlists/").partition("/")
            found = next((item for item in PLAYLISTS if item["ratingKey"] == key), None)
            if found is None:
                return None
            if more == "items":
                tracks = []
                for place, (album, number) in enumerate(found["songs"], 1):
                    record = next((r for r in self.records if r.key == album), None)
                    if record is None or number > len(record.songs):
                        continue
                    song = self.song(record, number)
                    song["playlistItemID"] = place
                    song["librarySectionID"] = 3
                    tracks.append(song)
                return page(tracks)
            return {"size": 1, "Metadata": [self.playlist(found)]}
        if path == "/hubs/search":
            words = query["query"].casefold()
            hits = [
                self.song(record, n)
                for record in self.records
                for n, title in enumerate(record.songs, 1)
                if words in title.casefold()
            ]
            return {"Hub": [{"type": "artist"}, {"type": "track", "Metadata": hits[:30]}]}
        if path.startswith("/library/metadata/"):
            key, _, more = path.removeprefix("/library/metadata/").partition("/")
            found = self.find(key)
            if found is None:
                return None
            record, number = found
            if more == "children":
                return page([self.song(record, n + 1) for n in range(len(record.songs))])
            item = self.song(record, number, True) if number else self.album(record)
            return {"size": 1, "Metadata": [item]}
        return None

    def decide(self, query: dict) -> tuple[int, dict]:
        if self.refuse_conversions:
            return 200, {"generalDecisionCode": 2000, "generalDecisionText": "Neither works."}
        target = query.get("X-Plex-Client-Profile-Extra", "")
        needed = ("type=musicProfile", "protocol=http", "container=mp3", "audioCodec=mp3")
        if not query.get("X-Plex-Client-Profile-Name") or any(n not in target for n in needed):
            return 400, {}
        self._decided.add(query["session"])
        return 200, {"generalDecisionCode": 1001, "transcodeDecisionCode": 1001}

    def conversion(self, query: dict) -> bytes | None:
        key = query.get("path", "").removeprefix("/library/metadata/")
        if query.get("session") not in self._decided or not self.find(key):
            return None
        self.conversions.append(query)
        sound = (FIXTURES / "sound" / "converted.mp3").read_bytes()
        if self.cut_conversions:
            self.cut_conversions -= 1
            return sound[: len(sound) // 2]
        return sound


class _Server(ThreadingHTTPServer):
    daemon_threads = True
    plex: Plex

    def handle_error(self, request, client_address) -> None:
        """The app may hang up, for example after Cancel."""


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server: _Server

    def log_message(self, *args) -> None: ...

    def do_GET(self) -> None:
        self._answer("GET")

    def do_POST(self) -> None:
        self._answer("POST")

    def do_DELETE(self) -> None:
        self._answer("DELETE")

    def _answer(self, method: str) -> None:
        plex, parts = self.server.plex, urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(parts.query).items()}
        plex.requests.append((method, parts.path))
        if "token" in self.path.lower():
            plex.trouble.append(f"a token in an address: {parts.path}")
        if parts.path.startswith("/api/v2/"):
            status, body = plex.cloud(method, parts.path, query, self.headers)
            self._json(body, status)
        elif plex.away:
            self.close_connection = True  # hang up without a word
        elif parts.path == "/identity":
            if self.headers.get("X-Plex-Token"):
                plex.trouble.append("a token before the server said who it is")
            self._json({"MediaContainer": {"machineIdentifier": MACHINE}})
        elif self.headers.get("X-Plex-Token") != SERVER_TOKEN:
            self._send(401, b"")
        else:
            self._library(plex, parts.path, query)

    def _library(self, plex: Plex, path: str, query: dict) -> None:
        if path == "/photo/:/transcode":
            url = query.get("url", "")
            if url.startswith("/playlists/"):
                cover = FIXTURES / "covers" / "paper-boats.jpg"
                self._send(200, cover.read_bytes(), "image/jpeg")
                return
            found = plex.find(url.split("/")[3])
            cover = FIXTURES / "covers" / f"{found[0].cover}.jpg" if found else None
            self._send(200, cover.read_bytes(), "image/jpeg") if cover else self._send(404, b"")
        elif path.startswith("/library/streams/"):
            self._lyrics(plex, path)
        elif path.startswith("/library/parts/"):
            self._part(plex, path)
        elif path == "/music/:/transcode/universal/decision":
            status, body = plex.decide(query)
            self._json({"MediaContainer": body}, status)
        elif path == "/music/:/transcode/universal/start.mp3":
            sound = plex.conversion(query)
            self._stream(plex, sound) if sound else self._send(400, b"")
        elif path == "/video/:/transcode/universal/stop":
            plex.stopped.append(query.get("session", ""))
            self._send(200, b"")
        else:
            start = int(self.headers.get("X-Plex-Container-Start") or 0)
            size = int(self.headers.get("X-Plex-Container-Size") or 20)
            body = plex.library(path, query, start, size)
            self._json({"MediaContainer": body}) if body else self._send(404, b"")

    def _lyrics(self, plex: Plex, path: str) -> None:
        try:
            ident = int(path.removeprefix("/library/streams/").partition(".")[0])
        except ValueError:
            self._send(404, b"")
            return
        key = str(ident - 50_000)
        words = plex.lyrics.get(key)
        if not words:
            self._send(404, b"")
            return
        body = words["body"]
        if words.get("json"):
            self._send(200, body.encode("utf-8"), "application/json")
        else:
            self._send(200, body.encode("utf-8"), "text/plain; charset=utf-8")

    def _part(self, plex: Plex, path: str) -> None:
        found = plex.find(path.split("/")[3])
        if not found:
            self._send(404, b"")
            return
        data = (FIXTURES / "sound" / found[0].sound).read_bytes()
        if data[:3] == b"ID3":
            size = 0
            for byte in data[6:10]:
                size = size << 7 | byte
            data = data[10 + size :]
        start = int(self.headers.get("Range", "bytes=0-").removeprefix("bytes=").rstrip("-"))
        self.send_response(206 if start else 200)
        self.send_header("Content-Length", str(len(data) - start))
        self.end_headers()
        body = data[start:]
        if plex.hang_up_after is not None:
            body, plex.hang_up_after = body[: plex.hang_up_after], None
            self.close_connection = True
        self._write(plex, body)

    def _stream(self, plex: Plex, body: bytes) -> None:
        """A conversion has no length: it ends when it ends."""
        self.send_response(200)
        self.send_header("Content-Type", "audio/mpeg")
        self.send_header("Transfer-Encoding", "chunked")
        self.end_headers()
        for at in range(0, len(body), 16384):
            piece = body[at : at + 16384]
            self._write(plex, f"{len(piece):x}\r\n".encode() + piece + b"\r\n")
        self.wfile.write(b"0\r\n\r\n")

    def _write(self, plex: Plex, body: bytes) -> None:
        for at in range(0, len(body), 8192):
            self.wfile.write(body[at : at + 8192])
            if plex.bytes_per_second:
                self.wfile.flush()
                time.sleep(8192 / plex.bytes_per_second)

    def _json(self, body: object, status: int = 200) -> None:
        data = b"" if body is None else json.dumps(body, ensure_ascii=False).encode()
        self._send(status, data, "application/json")

    def _send(self, status: int, body: bytes, kind: str = "text/plain") -> None:
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class _Stranger(_Handler):
    """Answers like a Plex server, but is not the one that was asked for."""

    def _answer(self, method: str) -> None:
        if self.headers.get("X-Plex-Token"):
            self.server.plex.trouble.append("a token was sent to a stranger")
        self._json({"MediaContainer": {"machineIdentifier": "someone-else"}})

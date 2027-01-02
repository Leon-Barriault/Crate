"""One line per thing the page can ask for."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from ..application.copying import CopyQueue
from ..application.player import Player
from ..application.session import Session
from ..domain.errors import CrateError
from ..domain.formats import Format
from ..i18n import LANGUAGES
from ..ports import Settings
from . import present

SIZES = (96, 320, 640)  # the pictures the page may ask for


@dataclass(frozen=True)
class Picture:
    data: bytes


class Bulletin(Protocol):
    @property
    def closed(self) -> bool: ...
    def tell(self, *topics: str) -> None: ...
    def wait(self, seen: dict[str, int], seconds: float) -> dict[str, int]: ...


class Routes:
    def __init__(
        self,
        session: Session,
        player: Player,
        queue: CopyQueue,
        settings: Settings,
        news: Bulletin,
        open_page: Callable[[str], None],
        leave: Callable[[], None],
        version: str,
    ) -> None:
        self._session, self._player, self._queue = session, player, queue
        self._settings, self._open_page, self._version = settings, open_page, version
        self._end = leave
        self.news = news
        self._topics: dict[str, Callable[[], Any]] = {
            "status": self._status,
            "library": lambda: {
                "count": len(session.albums()),
                "playlists": len(session.playlists()),
            },
            "player": lambda: present.player(player),
            "shelf": lambda: present.shelf(player),
            "jobs": lambda: present.jobs(queue),
        }
        self._gets: dict[str, Callable[[dict[str, str]], Any]] = {
            "/api/library": lambda q: [present.album(a) for a in session.albums()],
            "/api/playlists": lambda q: [present.playlist(p) for p in session.playlists()],
            "/api/album": lambda q: present.album_page(session.album(_text(q, "key"))),
            "/api/playlist": lambda q: present.playlist_page(session.playlist(_text(q, "key"))),
            "/api/search": lambda q: present.found(session.search(_text(q, "q"))),
            "/api/contents": lambda q: present.contents(player),
            "/api/picture": self._picture,
        }
        self._posts: dict[str, Callable[[dict], Any]] = {
            "/api/sign-in": self._sign_in,
            "/api/stop-signing-in": lambda b: session.stop_signing_in(),
            "/api/sign-out": self._sign_out,
            "/api/reconnect": lambda b: session.reconnect(),
            "/api/refresh": lambda b: session.refresh(),
            "/api/choose": lambda b: session.choose(_text(b, "server"), _text(b, "library")),
            "/api/copy": self._copy,
            "/api/cancel": lambda b: queue.cancel(_number(b, "job")),
            "/api/retry": lambda b: queue.retry(_number(b, "job")),
            "/api/remove": lambda b: player.remove(_text(b, "album"), _songs(b)),
            "/api/remove-others": lambda b: player.remove_others(_songs(b) or []),
            "/api/look": lambda b: player.look_again(),
            "/api/player": lambda b: player.choose(_text(b, "id")),
            "/api/eject": lambda b: player.eject(),
            "/api/settings": self._change_settings,
            "/api/leave": self._leave,
        }

    def topic(self, name: str) -> Any:
        return self._topics[name]()

    def get(self, path: str, query: dict[str, str]) -> Any:
        if path not in self._gets:
            raise CrateError("error_not_found")
        return self._gets[path](query)

    def post(self, path: str, body: dict) -> dict:
        if path not in self._posts:
            raise CrateError("error_not_found")
        answer = self._posts[path](body)
        return answer if isinstance(answer, dict) else {}

    def _status(self) -> dict:
        language = self._settings.get("language")
        return present.status(self._session, self._queue, language, self._version)

    def _picture(self, query: dict[str, str]) -> Picture:
        size = _number(query, "size")
        if size not in SIZES:
            raise CrateError("error_not_found")
        data = self._session.picture(_text(query, "path"), size)
        if data is None:
            raise CrateError("error_not_found")
        return Picture(data)

    def _sign_in(self, body: dict) -> dict:
        address = self._session.sign_in()
        self._open_page(address)
        return {"address": address}

    def _sign_out(self, body: dict) -> None:
        if self._queue.is_busy():
            raise CrateError("error_busy")
        self._session.sign_out()

    def _leave(self, body: dict) -> None:
        """Make room for a newer Crate."""
        if self._queue.is_busy():
            raise CrateError("error_busy")
        self._end()

    def _copy(self, body: dict) -> dict:
        if body.get("playlist"):
            return {"job": self._queue.add_playlist(_text(body, "playlist"), _songs(body)).id}
        return {"job": self._queue.add(_text(body, "album"), _songs(body)).id}

    def _change_settings(self, body: dict) -> None:
        if "format" in body:
            self._settings.put(format=Format.read(_text(body, "format")).value)
        if "lyrics" in body:
            if not isinstance(body["lyrics"], bool):
                raise CrateError("error_not_found")
            self._settings.put(lyrics=body["lyrics"])
            if body["lyrics"]:
                self._queue.fill_lyrics_later()
        if body.get("language") in LANGUAGES:
            self._settings.put(language=body["language"])
        self.news.tell("status")


def _text(values: dict, name: str) -> str:
    value = values.get(name)
    if not isinstance(value, str) or not value:
        raise CrateError("error_not_found")
    return value


def _songs(values: dict) -> list[str] | None:
    """Some songs of an album, or None for all of them."""
    songs = values.get("songs")
    if songs is None:
        return None
    if not isinstance(songs, list) or not all(isinstance(key, str) for key in songs):
        raise CrateError("error_not_found")
    return songs


def _number(values: dict, name: str) -> int:
    try:
        return int(values[name])
    except (KeyError, TypeError, ValueError):
        raise CrateError("error_not_found") from None

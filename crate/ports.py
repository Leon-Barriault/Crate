"""What the use cases need from the outside world."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from .domain.formats import Recipe
from .domain.music import Album, AlbumPage, Found, Library, Playlist, PlaylistPage, Song, Tags
from .domain.shelf import FoundSong, Shelf

Progress = Callable[[float], None]  # from 0 to 1
Stop = Callable[[], bool]  # True once the person pressed Cancel


@dataclass(frozen=True)
class Ticket:
    """A sign-in that waits for the person to accept it in the browser."""

    id: str
    code: str
    url: str


@dataclass(frozen=True)
class ServerCard:
    """A Plex server that the account may use, and where it may be found."""

    id: str
    name: str
    token: str
    addresses: tuple[str, ...]  # best first


@dataclass(frozen=True)
class Drive:
    """An MP3 player that is plugged in."""

    id: str
    root: str
    name: str  # its own name, or "" when it has none
    letter: str
    total: int
    free: int
    cluster: int = 32_768  # the smallest piece of room a file can take


class Account(Protocol):
    """The Plex account, on plex.tv."""

    def begin(self) -> Ticket: ...
    def accepted(self, ticket: Ticket) -> str | None:
        """The token once the person accepted, None while waiting."""

    def person(self, token: str) -> str: ...
    def servers(self, token: str) -> list[ServerCard]: ...
    def leave(self, token: str) -> None: ...


class MusicServer(Protocol):
    """One Plex server that answered."""

    id: str
    name: str

    def libraries(self) -> list[Library]: ...
    def albums(self, library: str) -> list[Album]: ...
    def album(self, key: str) -> AlbumPage: ...
    def playlists(self) -> list[Playlist]: ...
    def playlist(self, key: str) -> PlaylistPage: ...
    def search(self, library: str, words: str) -> Found: ...
    def picture(self, path: str, size: int) -> bytes | None: ...
    def lyrics(self, song: Song) -> str | None:
        """Timed LRC from this server, or None when there is none."""


class ServerFinder(Protocol):
    def reach(self, card: ServerCard) -> MusicServer:
        """The server at the best address that answers. ServerAway when none does."""


class Piece(Protocol):
    """A song that is ready to go on the player."""

    size: int

    def discard(self) -> None: ...


class SongMaker(Protocol):
    def make(
        self,
        server: MusicServer,
        song: Song,
        recipe: Recipe,
        tags: Tags,
        cover: bytes | None,
        progress: Progress,
        stop: Stop,
    ) -> Piece: ...


class Drives(Protocol):
    def plugged_in(self) -> list[Drive]: ...
    def eject(self, drive: Drive) -> bool: ...


class PlayerFiles(Protocol):
    """The music folder of a player. Raises PlayerAway when it is unplugged."""

    def shelf(self, drive: Drive) -> Shelf: ...
    def save(self, drive: Drive, shelf: Shelf) -> None: ...
    def names(self, drive: Drive, folder: str) -> set[str]: ...
    def put(self, drive: Drive, piece: Piece, path: str, progress: Progress, stop: Stop) -> int: ...
    def put_text(self, drive: Drive, path: str, text: str) -> int: ...
    def remove(self, drive: Drive, paths: list[str]) -> None: ...
    def songs(self, drive: Drive) -> list[FoundSong]:
        """Every song in the music folder, whoever put it there."""


class Settings(Protocol):
    def get(self, name: str, default: Any = None) -> Any: ...
    def put(self, **values: Any) -> None: ...
    def secret(self, name: str) -> str | None: ...
    def keep_secret(self, name: str, value: str | None) -> None: ...


class News(Protocol):
    """Tells the page that something changed."""

    def tell(self, *topics: str) -> None: ...

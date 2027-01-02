"""The record of what Crate put on a player. It travels with the player.

By itself, Crate deletes only what is written here. Whatever else is on the
player belongs to someone else, and goes only when a person asks for it.
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field

from .lyrics import beside

VERSION = 2
_NUMBER = re.compile(r"(?:(\d+)-)?(\d+) ")


@dataclass
class ShelfSong:
    file: str  # the name inside the album's folder
    size: int
    format: str
    title: str = ""
    lyrics: int = 0  # bytes of the .lrc file Crate wrote; 0 when it wrote none

    @property
    def number(self) -> str:
        """'7', or '2-7' on the second disc. Empty for a song without one."""
        found = _NUMBER.match(self.file)
        if not found or self.title.startswith(found[0]):  # "99 Luftballons" has none
            return ""
        disc, number = found.groups()
        return f"{disc}-{int(number)}" if disc else str(int(number))


@dataclass(frozen=True)
class FoundSong:
    """A song file on the player, whoever put it there."""

    path: str  # below the music folder, with forward slashes
    size: int


@dataclass
class ShelfAlbum:
    title: str
    artist: str
    folder: str  # below the music folder, with forward slashes
    year: int | None = None
    cover: str = ""
    colors: list[str] = field(default_factory=list)
    added: int = 0
    songs: dict[str, ShelfSong] = field(default_factory=dict)

    @property
    def size(self) -> int:
        return sum(song.size + song.lyrics for song in self.songs.values())

    def in_order(self) -> list[tuple[str, ShelfSong]]:
        """The songs as the player lists them: by the name of the file."""
        return sorted(self.songs.items(), key=lambda item: item[1].file.casefold())


@dataclass
class ShelfPlaylist:
    title: str
    folder: str  # below the music folder, with forward slashes
    cover: str = ""
    colors: list[str] = field(default_factory=list)
    added: int = 0
    smart: bool = False
    listing: str = ""  # Playlist.m3u8, once every song asked for is there
    songs: dict[str, ShelfSong] = field(default_factory=dict)

    @property
    def size(self) -> int:
        return sum(song.size for song in self.songs.values())

    def in_order(self) -> list[tuple[str, ShelfSong]]:
        """The songs as the player lists them: by the name of the file."""
        return sorted(self.songs.items(), key=lambda item: item[1].file.casefold())


def lyrics_without_a_song(leaving: Iterable[str], staying: Iterable[str]) -> list[str]:
    """The lyrics files that nobody needs once these songs are gone.

    Players read them from a file with the name of the song.
    """
    needed = {beside(path).casefold() for path in staying}
    return [file for path in leaving if (file := beside(path)).casefold() not in needed]


def _lyrics_size(value: object) -> int:
    try:
        size = int(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return 0
    return size if size > 0 else 0


def is_safe(path: str) -> bool:
    """A record can be damaged or forged. It must never point outside."""
    parts = path.split("/")
    return all(p not in {"", ".", ".."} and not set(p) & {":", "\\", "\x00"} for p in parts)


@dataclass
class Shelf:
    albums: dict[str, ShelfAlbum] = field(default_factory=dict)
    playlists: dict[str, ShelfPlaylist] = field(default_factory=dict)
    # The file being written right now. Still here later, it is half a song, and
    # it is ours to remove.
    unfinished: str | None = None

    def song(self, album_id: str, song_key: str) -> ShelfSong | None:
        holder = self.albums.get(album_id) or self.playlists.get(album_id)
        return holder.songs.get(song_key) if holder else None

    def has(self, album_id: str, song_key: str, format_name: str) -> bool:
        song = self.song(album_id, song_key)
        return song is not None and song.format == format_name

    def path(self, album_id: str, song_key: str) -> str | None:
        song = self.song(album_id, song_key)
        holder = self.albums.get(album_id) or self.playlists.get(album_id)
        return f"{holder.folder}/{song.file}" if song and holder else None

    def paths(self) -> set[str]:
        """Every file that is Crate's, also the one that is being written."""
        songs = {
            f"{album.folder}/{song.file}"
            for album in self.albums.values()
            for song in album.songs.values()
        }
        songs |= {
            f"{playlist.folder}/{song.file}"
            for playlist in self.playlists.values()
            for song in playlist.songs.values()
        }
        songs |= {
            f"{playlist.folder}/{playlist.listing}"
            for playlist in self.playlists.values()
            if playlist.listing
        }
        words = {
            beside(f"{holder.folder}/{song.file}")
            for holder in (*self.albums.values(), *self.playlists.values())
            for song in holder.songs.values()
            if song.lyrics
        }
        return songs | words | ({self.unfinished} if self.unfinished else set())

    def others(self, found: Iterable[FoundSong]) -> list[FoundSong]:
        """The songs that are not Crate's. A player does not tell capitals apart."""
        ours = {path.casefold() for path in self.paths()}
        return [song for song in found if song.path.casefold() not in ours]

    def folders_of_others(self, album_id: str) -> set[str]:
        folders = {album.folder for key, album in self.albums.items() if key != album_id}
        folders |= {playlist.folder for key, playlist in self.playlists.items() if key != album_id}
        return folders

    def forget(self, album_id: str, song_key: str) -> None:
        album = self.albums.get(album_id)
        if album:
            album.songs.pop(song_key, None)
            if not album.songs:
                del self.albums[album_id]
            return
        playlist = self.playlists.get(album_id)
        if playlist:
            playlist.songs.pop(song_key, None)
            playlist.listing = ""
            if not playlist.songs:
                del self.playlists[album_id]

    def settle(self) -> str | None:
        """Give up on the file that was being written when the player left.

        Returns its path, so that it can be deleted. A song that was being
        replaced under the same name is gone with it.
        """
        path, self.unfinished = self.unfinished, None
        for album_id, album in list(self.albums.items()):
            for key, song in list(album.songs.items()):
                if f"{album.folder}/{song.file}" == path:
                    self.forget(album_id, key)
        for playlist_id, playlist in list(self.playlists.items()):
            if playlist.listing and f"{playlist.folder}/{playlist.listing}" == path:
                playlist.listing = ""
            for key, song in list(playlist.songs.items()):
                if f"{playlist.folder}/{song.file}" == path:
                    self.forget(playlist_id, key)
        return path

    @property
    def size(self) -> int:
        return sum(album.size for album in self.albums.values()) + sum(
            playlist.size for playlist in self.playlists.values()
        )

    def to_dict(self) -> dict:
        return {
            "app": "Crate",
            "version": VERSION,
            "unfinished": self.unfinished,
            "albums": {key: asdict(album) for key, album in self.albums.items()},
            "playlists": {key: asdict(playlist) for key, playlist in self.playlists.items()},
        }

    @classmethod
    def from_dict(cls, data: object) -> Shelf:
        """Read a record. Anything unexpected is left out rather than trusted."""
        shelf = cls()
        if not isinstance(data, dict):
            return shelf
        unfinished = data.get("unfinished")
        if isinstance(unfinished, str) and is_safe(unfinished):
            shelf.unfinished = unfinished
        albums = data.get("albums")
        for key, raw in (albums if isinstance(albums, dict) else {}).items():
            try:
                songs = {
                    str(k): ShelfSong(
                        str(s["file"]),
                        int(s["size"]),
                        str(s["format"]),
                        str(s.get("title", "")),
                        _lyrics_size(s.get("lyrics")),
                    )
                    for k, s in raw["songs"].items()
                    if is_safe(str(s["file"])) and "/" not in str(s["file"])
                }
                album = ShelfAlbum(
                    title=str(raw["title"]),
                    artist=str(raw["artist"]),
                    folder=str(raw["folder"]),
                    year=raw.get("year") if isinstance(raw.get("year"), int) else None,
                    cover=str(raw.get("cover", "")),
                    colors=[str(c) for c in raw.get("colors", [])],
                    added=int(raw.get("added", 0)),
                    songs=songs,
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if songs and is_safe(album.folder):
                shelf.albums[str(key)] = album
        playlists = data.get("playlists")
        for key, raw in (playlists if isinstance(playlists, dict) else {}).items():
            try:
                songs = {
                    str(k): ShelfSong(
                        str(s["file"]), int(s["size"]), str(s["format"]), str(s.get("title", ""))
                    )
                    for k, s in raw["songs"].items()
                    if is_safe(str(s["file"])) and "/" not in str(s["file"])
                }
                listing = str(raw.get("listing") or "")
                playlist = ShelfPlaylist(
                    title=str(raw["title"]),
                    folder=str(raw["folder"]),
                    cover=str(raw.get("cover", "")),
                    colors=[str(c) for c in raw.get("colors", [])],
                    added=int(raw.get("added", 0)),
                    smart=bool(raw.get("smart")),
                    listing=listing if listing and is_safe(listing) and "/" not in listing else "",
                    songs=songs,
                )
            except (KeyError, TypeError, ValueError, AttributeError):
                continue
            if songs and is_safe(playlist.folder):
                shelf.playlists[str(key)] = playlist
        return shelf

"""Looking after the MP3 player that is plugged in."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from ..domain.errors import CrateError, PlayerAway
from ..domain.lyrics import beside
from ..domain.music import Album
from ..domain.shelf import FoundSong, Shelf, ShelfAlbum, ShelfSong, lyrics_without_a_song
from ..ports import Drive, Drives, News, PlayerFiles, Settings
from .session import in_background

log = logging.getLogger(__name__)


class Player:
    """Knows which player is plugged in, and what Crate put on it."""

    def __init__(
        self,
        drives: Drives,
        files: PlayerFiles,
        settings: Settings,
        news: News,
        run: Callable[[Callable[[], None]], None] = in_background,
    ) -> None:
        self._drives, self._files = drives, files
        self._settings, self._news, self._run = settings, news, run
        self._lock = threading.RLock()
        self._seen: list[Drive] = []
        self._current: Drive | None = None
        self.shelf = Shelf()
        self.others: list[FoundSong] = []
        self.busy: Callable[[], bool] = lambda: False
        self.busy_with: Callable[[str], bool] = lambda album_id: False

    # ---- finding it

    @property
    def current(self) -> Drive | None:
        return self._current

    @property
    def plugged_in(self) -> list[Drive]:
        return list(self._seen)

    def look(self) -> None:
        """See what is plugged in. Called every second or two."""
        seen = self._drives.plugged_in()
        with self._lock:
            if seen == self._seen:
                return
            before, now = self._current, self._pick(seen)
            self._seen = seen
            changed = (before and before.id) != (now and now.id)
            if changed:
                self._use(now)
            else:
                self._current = now
        self._news.tell("player", "shelf") if changed else self._news.tell("player")

    def choose(self, drive_id: str) -> None:
        """Use another drive, and remember it."""
        with self._lock:
            drive = next((d for d in self._seen if d.id == drive_id), None)
            if drive is None:
                raise PlayerAway
            if self.busy():
                raise CrateError("error_busy")
            self._settings.put(player=drive.id)
            self._use(drive)
        self._news.tell("player", "shelf")

    def _pick(self, seen: list[Drive]) -> Drive | None:
        """The one in use, else the one used last time, else the first."""
        for wanted in (self._current and self._current.id, self._settings.get("player")):
            for drive in seen:
                if drive.id == wanted:
                    return drive
        return seen[0] if seen else None

    def _use(self, drive: Drive | None) -> None:
        """Read what is on a player, and only then say that it is here.

        The queue may be waiting for this player. It must never see the player
        together with an empty record, because it would write that record back.
        """
        self._current = None
        self.shelf, self.others = Shelf(), []
        if drive is None:
            return
        try:
            shelf = self._files.shelf(drive)
            self._repair(drive, shelf)
        except PlayerAway:
            return
        self.shelf, self._current = shelf, drive
        self._run(lambda: self._find_others(drive))

    def _repair(self, drive: Drive, shelf: Shelf) -> None:
        """Make the record match the player: half songs go, deleted ones too."""
        before = shelf.to_dict()
        half = shelf.settle()
        if half:
            self._files.remove(drive, [half])
        for album_id, album in list(shelf.albums.items()):
            there = {name.casefold() for name in self._files.names(drive, album.folder)}
            for key, song in list(album.songs.items()):
                path = f"{album.folder}/{song.file}"
                if song.file.casefold() not in there:
                    if song.lyrics:
                        self._files.remove(drive, [beside(path)])
                    shelf.forget(album_id, key)
                elif song.lyrics and beside(song.file).casefold() not in there:
                    song.lyrics = 0
        if shelf.to_dict() != before:
            self._files.save(drive, shelf)

    def _find_others(self, drive: Drive) -> None:
        try:
            found = self._files.songs(drive)
        except CrateError:
            return
        with self._lock:
            if self._current is None or self._current.id != drive.id:
                return
            # Compared with the record of this moment: songs may have arrived
            # while the player was being read.
            others = self.shelf.others(found)
            changed, self.others = others != self.others, others
        if changed:
            self._news.tell("player")

    def look_again(self) -> None:
        """Read the player once more. Files come and go without Crate too."""
        drive = self._current
        if drive is not None:
            self._run(lambda: self._read_again(drive))

    def _read_again(self, drive: Drive) -> None:
        with self._lock:
            # While songs arrive, the record is ahead of what can be seen.
            if self._current is None or self._current.id != drive.id or self.busy():
                return
            before = self.shelf.to_dict()
            try:
                self._repair(drive, self.shelf)
            except CrateError:
                return
            changed = self.shelf.to_dict() != before
        if changed:
            self._news.tell("shelf")
        self._find_others(drive)

    # ---- changing it

    def record(self, album_id: str, album: Album, folder: str, key: str, song: ShelfSong) -> None:
        """Write down that a song is now on the player."""
        with self._lock:
            entry = self.shelf.albums.get(album_id)
            if entry is None:
                entry = ShelfAlbum(album.title, album.artist, folder)
                self.shelf.albums[album_id] = entry
            entry.title, entry.artist, entry.year = album.title, album.artist, album.year
            entry.cover, entry.colors, entry.added = album.cover, list(album.colors), album.added
            entry.songs[key] = song
            self.shelf.unfinished = None
            self.save()
        self._news.tell("shelf")

    def begin(self, path: str) -> None:
        """Write down which file is about to be written.

        If the player is unplugged now, the half-written file is known to be
        ours, and it is removed the next time.
        """
        with self._lock:
            self.shelf.unfinished = path
            self.save()

    def give_up(self) -> None:
        """Remove the file that was being written."""
        with self._lock:
            half = self.shelf.settle()
            if half and self._current:
                self._files.remove(self._current, [half])
            self.save()

    def save(self) -> None:
        if self._current is None:
            raise PlayerAway
        self._files.save(self._current, self.shelf)

    def remove(self, album_id: str, songs: list[str] | None = None) -> None:
        """Take an album off, or some songs of it. Only files that Crate wrote are deleted."""
        with self._lock:
            drive, album = self._current, self.shelf.albums.get(album_id)
            if drive is None:
                raise PlayerAway
            if album is None:
                raise CrateError("error_not_found")
            if self.busy_with(album_id):
                raise CrateError("error_busy")
            keys = list(album.songs) if songs is None else songs
            if not keys or any(key not in album.songs for key in keys):
                raise CrateError("error_not_found")
            leaving = [f"{album.folder}/{album.songs[key].file}" for key in keys]
            ours = [
                path for key, path in zip(keys, leaving, strict=True) if album.songs[key].lyrics
            ]
            staying = [
                f"{other.folder}/{song.file}"
                for other_id, other in self.shelf.albums.items()
                for song_key, song in other.songs.items()
                if not (other_id == album_id and song_key in keys)
            ]
            staying += [song.path for song in self.others]
            self._files.remove(drive, [*leaving, *lyrics_without_a_song(ours, staying)])
            for key in keys:
                self.shelf.forget(album_id, key)
            self.save()
        self._news.tell("shelf")
        self.look()

    def remove_others(self, songs: list[str]) -> None:
        """Delete songs that Crate did not copy. A person picked them, and said yes.

        Only songs that Crate found by itself are accepted, and never its own:
        a path that comes from somewhere else is refused.
        """
        with self._lock:
            drive = self._current
            if drive is None:
                raise PlayerAway
            others = {song.path for song in self.shelf.others(self.others)}
            if not songs or not others.issuperset(songs):
                raise CrateError("error_not_found")
            staying = (others - set(songs)) | self.shelf.paths()
            try:
                self._files.remove(drive, [*songs, *lyrics_without_a_song(songs, staying)])
            finally:
                self._find_others(drive)  # also when only some of them could go
        self.look()

    def eject(self) -> None:
        drive = self._current
        if drive is None:
            raise PlayerAway
        if self.busy():
            raise CrateError("error_busy")
        if not self._drives.eject(drive):
            raise CrateError("error_eject")
        self.look()

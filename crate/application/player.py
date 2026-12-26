"""Looking after the MP3 player that is plugged in."""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable

from ..domain.errors import CrateError, PlayerAway
from ..domain.music import Album
from ..domain.shelf import Shelf, ShelfAlbum, ShelfSong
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
        self.others = (0, 0)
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
        self.shelf, self.others = Shelf(), (0, 0)
        if drive is None:
            return
        try:
            shelf = self._files.shelf(drive)
            self._repair(drive, shelf)
        except PlayerAway:
            return
        self.shelf, self._current = shelf, drive
        self._run(lambda: self._count_others(drive, shelf))

    def _repair(self, drive: Drive, shelf: Shelf) -> None:
        """Make the record match the player: half songs go, deleted ones too."""
        before = shelf.to_dict()
        half = shelf.settle()
        if half:
            self._files.remove(drive, [half])
        for album_id, album in list(shelf.albums.items()):
            there = {name.casefold() for name in self._files.names(drive, album.folder)}
            for key, song in list(album.songs.items()):
                if song.file.casefold() not in there:
                    shelf.forget(album_id, key)
        if shelf.to_dict() != before:
            self._files.save(drive, shelf)

    def _count_others(self, drive: Drive, shelf: Shelf) -> None:
        try:
            others = self._files.others(drive, shelf)
        except PlayerAway:
            return
        if self._current and self._current.id == drive.id:
            self.others = others
            self._news.tell("player")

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

    def remove(self, album_id: str) -> None:
        """Take an album off. Only files that Crate wrote are deleted."""
        with self._lock:
            drive, album = self._current, self.shelf.albums.get(album_id)
            if drive is None:
                raise PlayerAway
            if album is None:
                raise CrateError("error_not_found")
            if self.busy_with(album_id):
                raise CrateError("error_busy")
            self._files.remove(drive, [f"{album.folder}/{s.file}" for s in album.songs.values()])
            del self.shelf.albums[album_id]
            self.save()
        self._news.tell("shelf")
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

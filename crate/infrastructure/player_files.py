"""The music folder of a player: reading, writing, and removing songs."""

from __future__ import annotations

import contextlib
import ctypes
import errno
import json
import logging
import os
import sys
import time
from collections.abc import Iterator
from pathlib import Path

from ..domain.errors import CrateError, NoRoom, PlayerAway, Stopped
from ..domain.shelf import FoundSong, Shelf, is_safe
from ..ports import Drive, Progress, Stop
from .sound.maker import LocalPiece

log = logging.getLogger(__name__)

MUSIC_FOLDERS = ("music", "musique")
RECORD = ".crate.json"
CHUNK = 1 << 20
SURE_EVERY = 4 * CHUNK  # bytes between two moments at which the player has it all
SOUNDS = {
    ".aac", ".aif", ".aiff", ".alac", ".ape", ".dsf", ".flac", ".m4a", ".mp3", ".ogg", ".opus",
    ".wav", ".wma",
}  # fmt: skip
DISK_FULL = {errno.ENOSPC, errno.EDQUOT} if hasattr(errno, "EDQUOT") else {errno.ENOSPC}
WINDOWS_DISK_FULL = {39, 112}
HIDDEN = 0x02


class PlayerDisk:
    """Raises PlayerAway for whatever goes wrong once the player is gone."""

    def shelf(self, drive: Drive) -> Shelf:
        with _talking_to(drive):
            music = _music(drive)
            for name in (RECORD, f"{RECORD}.new"):
                try:
                    return Shelf.from_dict(json.loads((music / name).read_text(encoding="utf-8")))
                except FileNotFoundError:
                    continue
                except ValueError:
                    log.warning("the record on the player is damaged")
        return Shelf()

    def save(self, drive: Drive, shelf: Shelf) -> None:
        with _talking_to(drive):
            music = _music(drive)
            music.mkdir(exist_ok=True)
            new = music / f"{RECORD}.new"
            with new.open("w", encoding="utf-8") as file:
                json.dump(shelf.to_dict(), file, ensure_ascii=False, separators=(",", ":"))
                file.flush()
                os.fsync(file.fileno())
            os.replace(new, music / RECORD)
            _hide(music / RECORD)

    def names(self, drive: Drive, folder: str) -> set[str]:
        with _talking_to(drive):
            try:
                return set(os.listdir(_inside(drive, folder)))
            except (FileNotFoundError, NotADirectoryError):
                return set()

    def put(
        self, drive: Drive, piece: LocalPiece, path: str, progress: Progress, stop: Stop
    ) -> int:
        target = _inside(drive, path)
        with _talking_to(drive, piece.size):
            target.parent.mkdir(parents=True, exist_ok=True)
            written = 0
            with piece.path.open("rb") as reading, target.open("wb") as writing:
                while chunk := reading.read(CHUNK):
                    if stop():
                        raise Stopped
                    writing.write(chunk)
                    written += len(chunk)
                    if written % SURE_EVERY == 0:
                        _make_sure(writing)
                    progress(written / piece.size)
                _make_sure(writing)
            if target.stat().st_size != piece.size:
                raise CrateError("error_player_write")
        return piece.size

    def put_text(self, drive: Drive, path: str, text: str) -> int:
        """A small text file, such as lyrics or a playlist listing. Written whole."""
        data = text.encode("utf-8")
        target = _inside(drive, path)
        with _talking_to(drive, len(data)):
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("wb") as writing:
                writing.write(data)
                _make_sure(writing)
            if target.stat().st_size != len(data):
                raise CrateError("error_player_write")
        return len(data)

    def remove(self, drive: Drive, paths: list[str]) -> None:
        """Delete these files, then the folders that are empty because of it."""
        with _talking_to(drive):
            folders = set()
            for path in paths:
                target = _inside(drive, path)
                target.unlink(missing_ok=True)
                folders.add(target.parent)
            music = _music(drive)
            for folder in folders:
                while folder != music and music in folder.parents:
                    try:
                        folder.rmdir()
                    except OSError:
                        break  # not empty, or not there
                    folder = folder.parent

    def songs(self, drive: Drive) -> list[FoundSong]:
        with _talking_to(drive):
            music = _music(drive)
            found = []
            for folder, _, files in os.walk(music):
                for name in files:
                    path = Path(folder, name)
                    if path.suffix.lower() in SOUNDS:
                        inside = path.relative_to(music).as_posix()
                        found.append(FoundSong(inside, path.stat().st_size))
            return sorted(found, key=lambda song: song.path.casefold().split("/"))


def _music(drive: Drive) -> Path:
    """The folder where this player looks for music."""
    root = Path(drive.root)
    for entry in sorted(os.scandir(root), key=lambda e: e.name):
        if entry.name.lower() in MUSIC_FOLDERS and entry.is_dir():
            return root / entry.name
    return root / "Music"


def _inside(drive: Drive, path: str) -> Path:
    """The place of a path on the player. Never outside the music folder."""
    if not is_safe(path):
        raise CrateError("error_unexpected")
    music = _music(drive)
    target = music.joinpath(*path.split("/"))
    if not target.resolve().is_relative_to(music.resolve()):
        raise CrateError("error_unexpected")
    return target


def _make_sure(file) -> None:
    """Wait until the player has everything. Unplugging is safe afterwards."""
    file.flush()
    os.fsync(file.fileno())


def _hide(path: Path) -> None:
    if sys.platform == "win32":
        ctypes.windll.kernel32.SetFileAttributesW(str(path), HIDDEN)


@contextlib.contextmanager
def _talking_to(drive: Drive, size: int = 0) -> Iterator[None]:
    """Say what an error on the player means for the person."""
    try:
        yield
    except OSError as error:
        if getattr(error, "winerror", None) in WINDOWS_DISK_FULL or error.errno in DISK_FULL:
            raise NoRoom(size) from None
        if _is_gone(drive):
            raise PlayerAway from None
        log.warning("the player refused: %s", error)
        raise CrateError("error_player_write") from None


def _is_gone(drive: Drive) -> bool:
    """Windows needs a moment to notice that a drive has left."""
    for _ in range(6):
        try:
            os.listdir(drive.root)
        except OSError:
            return True
        time.sleep(0.25)
    return False

"""Folders that behave like players: for the tests, and for trying Crate."""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from ...ports import Drive


class FolderDrives:
    """A folder that is renamed or deleted is a player that is unplugged."""

    def __init__(self, folders: Iterable[Path], capacity: int = 62_100_000_000) -> None:
        self._folders, self._capacity = [Path(f) for f in folders], capacity
        self._ejected: set[Path] = set()

    def plugged_in(self) -> list[Drive]:
        drives = []
        for folder in self._folders:
            if not folder.is_dir():
                self._ejected.discard(folder)  # it was really unplugged
                continue
            if folder in self._ejected:
                continue
            try:
                used = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
            except OSError:
                continue
            drives.append(
                Drive(
                    id=folder.name,
                    root=str(folder),
                    name="",
                    letter="F:",
                    total=self._capacity,
                    free=max(self._capacity - used, 0),
                )
            )
        return drives

    def eject(self, drive: Drive) -> bool:
        self._ejected.add(Path(drive.root))
        return True

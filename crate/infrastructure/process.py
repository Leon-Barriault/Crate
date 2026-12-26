"""Other programs on this computer: whether one still runs, and which one goes first."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import IO

if sys.platform == "win32":
    import ctypes
    import msvcrt
    from ctypes import wintypes

    SYNCHRONIZE = 0x00100000
    STILL_RUNNING = 0x102

    def is_running(number: int) -> bool:
        """Windows keeps the files of a program locked until this says no."""
        kernel = ctypes.WinDLL("kernel32")
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        handle = kernel.OpenProcess(SYNCHRONIZE, False, number)
        if not handle:
            return False
        try:
            return kernel.WaitForSingleObject(handle, 0) == STILL_RUNNING
        finally:
            kernel.CloseHandle(handle)

    def _hold(file: IO[bytes]) -> None:
        msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)

else:
    import fcntl

    def is_running(number: int) -> bool:
        try:
            os.kill(number, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

    def _hold(file: IO[bytes]) -> None:
        fcntl.flock(file, fcntl.LOCK_EX | fcntl.LOCK_NB)


class Lock:
    """Only one program at a time can have it. It is free again when that program ends."""

    def __init__(self, path: Path) -> None:
        self._path = path
        self._file: IO[bytes] | None = None

    def take(self) -> bool:
        """Whether it is ours, now or already."""
        if self._file is None:
            file = self._path.open("ab")
            try:
                _hold(file)
            except OSError:
                file.close()
                return False
            self._file = file
        return True

    def __enter__(self) -> Lock:
        return self

    def __exit__(self, *_: object) -> None:
        if self._file is not None:
            self._file.close()
            self._file = None

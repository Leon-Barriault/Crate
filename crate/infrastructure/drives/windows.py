"""Players that Windows shows as a drive.

Everything here only reads, except eject(), which asks Windows to do what
"Eject" in the Explorer does.
"""

from __future__ import annotations

import ctypes
import logging
import os
import string
import subprocess
import time
from ctypes import wintypes

from ...ports import Drive

log = logging.getLogger(__name__)

REMOVABLE, FIXED = 2, 3
BUS_USB = 7
QUIET = 0x0001 | 0x8000  # no "please insert a disk" for an empty card slot
STORAGE_QUERY = 0x002D1400
SHARE_ALL = 0x7
OPEN_EXISTING = 3
NO_HANDLE = ctypes.c_void_p(-1).value


class WindowsDrives:
    def __init__(self) -> None:
        self._kernel = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined]
        self._kernel.CreateFileW.restype = wintypes.HANDLE
        self._kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        self._kernel.DeviceIoControl.argtypes = [
            wintypes.HANDLE, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD,
            ctypes.c_void_p, wintypes.DWORD, ctypes.c_void_p, ctypes.c_void_p,
        ]  # fmt: skip
        self._kinds: dict[str, bool] = {}

    def plugged_in(self) -> list[Drive]:
        self._kernel.SetThreadErrorMode(QUIET, None)
        letters = self._kernel.GetLogicalDrives()
        present = {c for i, c in enumerate(string.ascii_uppercase) if letters >> i & 1}
        self._kinds = {c: usb for c, usb in self._kinds.items() if c in present}
        found: list[tuple[bool, bool, Drive]] = []
        for letter in sorted(present - {"A", "B", "C"}):
            root = f"{letter}:\\"
            kind = self._kernel.GetDriveTypeW(root)
            if kind == REMOVABLE or (kind == FIXED and self._is_usb(letter)):
                drive = self._read(letter, root)
                if drive:
                    without_music = not os.path.isdir(f"{root}Music")
                    found.append((kind == FIXED, without_music, drive))
        # A backup disk on USB must not be taken for the player: real removable
        # drives come first, and among them the ones with a music folder.
        return [drive for _, _, drive in sorted(found, key=lambda f: (f[0], f[1], f[2].letter))]

    def _read(self, letter: str, root: str) -> Drive | None:
        """What is in the drive, or None for an empty slot of a card reader."""
        name = ctypes.create_unicode_buffer(261)
        serial = wintypes.DWORD()
        found = self._kernel.GetVolumeInformationW(
            root, name, len(name), ctypes.byref(serial), None, None, None, 0
        )
        if not found:
            return None
        free, total = ctypes.c_ulonglong(), ctypes.c_ulonglong()
        if not self._kernel.GetDiskFreeSpaceExW(
            root, ctypes.byref(free), ctypes.byref(total), None
        ):
            return None
        return Drive(
            id=f"{serial.value:08X}",
            root=root,
            name=name.value,
            letter=f"{letter}:",
            total=total.value,
            free=free.value,
            cluster=self._cluster(root),
        )

    def _cluster(self, root: str) -> int:
        sectors, size, free, total = (wintypes.DWORD() for _ in range(4))
        found = self._kernel.GetDiskFreeSpaceW(
            root, *(ctypes.byref(value) for value in (sectors, size, free, total))
        )
        return sectors.value * size.value if found else 65_536

    def _is_usb(self, letter: str) -> bool:
        """Some large players say they are a fixed disk. A USB disk is on USB."""
        if letter not in self._kinds:
            self._kinds[letter] = self._bus(letter) == BUS_USB
        return self._kinds[letter]

    def _bus(self, letter: str) -> int | None:
        handle = self._kernel.CreateFileW(
            f"\\\\.\\{letter}:", 0, SHARE_ALL, None, OPEN_EXISTING, 0, None
        )
        if handle in (None, NO_HANDLE):
            return None
        try:
            query = (ctypes.c_byte * 12)()  # "describe this device"
            answer = (ctypes.c_ubyte * 1024)()
            size = wintypes.DWORD()
            found = self._kernel.DeviceIoControl(
                handle, STORAGE_QUERY, query, len(query),
                answer, len(answer), ctypes.byref(size), None,
            )  # fmt: skip
            # The bus is the 32-bit number at byte 28 of the answer.
            return int.from_bytes(bytes(answer[28:32]), "little") if found else None
        finally:
            self._kernel.CloseHandle(handle)

    def eject(self, drive: Drive) -> bool:
        """Ask the Explorer to eject the drive, and see whether it left."""
        script = (
            "$shell = New-Object -ComObject Shell.Application;"
            f"$drive = $shell.NameSpace(17).ParseName('{drive.letter[0]}:');"
            "if ($drive) { $drive.InvokeVerb('Eject'); Start-Sleep -Seconds 4 }"
        )
        try:
            subprocess.run(  # noqa: S603 - a fixed script with one letter in it
                ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],  # noqa: S607
                creationflags=0x08000000,  # no window
                timeout=25,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as error:
            log.warning("eject failed: %s", error)
        for _ in range(10):
            if all(d.id != drive.id for d in self.plugged_in()):
                return True
            time.sleep(0.3)
        return False

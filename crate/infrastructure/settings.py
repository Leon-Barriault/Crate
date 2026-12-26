"""What Crate remembers, in the user's own app data folder.

Never next to the code, so nothing private can end up in Git. Tokens are
encrypted by Windows for this user on this computer.
"""

from __future__ import annotations

import base64
import binascii
import ctypes
import json
import logging
import os
import sys
import threading
from pathlib import Path
from typing import Any

log = logging.getLogger(__name__)


def data_folder() -> Path:
    if chosen := os.environ.get("CRATE_HOME"):
        return Path(chosen)
    if sys.platform == "win32":
        return Path(os.environ["LOCALAPPDATA"]) / "Crate"
    return Path.home() / ".local" / "share" / "crate"


class SettingsFile:
    def __init__(self, path: Path) -> None:
        self._path, self._lock = path, threading.Lock()
        try:
            values = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            values = {}
        self._values: dict[str, Any] = values if isinstance(values, dict) else {}

    def get(self, name: str, default: Any = None) -> Any:
        value = self._values.get(name)
        return default if value is None else value

    def put(self, **values: Any) -> None:
        with self._lock:
            changed = {k: v for k, v in values.items() if self._values.get(k) != v}
            if not changed:
                return
            self._values.update(changed)
            self._values = {k: v for k, v in self._values.items() if v is not None}
            self._path.parent.mkdir(parents=True, exist_ok=True)
            new = self._path.with_suffix(".new")
            new.write_text(json.dumps(self._values, ensure_ascii=False, indent=1), encoding="utf-8")
            if sys.platform != "win32":
                new.chmod(0o600)
            os.replace(new, self._path)

    def secret(self, name: str) -> str | None:
        """None when there is none, or when it was made on another computer."""
        stored = self.get(f"{name}_locked")
        if not isinstance(stored, str):
            return None
        try:
            return _unlock(base64.b64decode(stored)).decode("utf-8")
        except (OSError, ValueError, binascii.Error):
            log.warning("a stored secret cannot be read on this computer")
            return None

    def keep_secret(self, name: str, value: str | None) -> None:
        locked = base64.b64encode(_lock(value.encode("utf-8"))).decode("ascii") if value else None
        self.put(**{f"{name}_locked": locked})


if sys.platform == "win32":
    from ctypes import wintypes

    class _Blob(ctypes.Structure):
        _fields_ = [("size", wintypes.DWORD), ("data", ctypes.POINTER(ctypes.c_char))]

    def _windows_crypt(name: str, data: bytes) -> bytes:
        crypt = ctypes.WinDLL("crypt32", use_last_error=True)
        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.LocalFree.argtypes = [ctypes.c_void_p]
        buffer = ctypes.create_string_buffer(data, len(data))
        given = _Blob(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_char)))
        made = _Blob()
        without_a_window = 0x1
        if not getattr(crypt, name)(
            ctypes.byref(given), None, None, None, None, without_a_window, ctypes.byref(made)
        ):
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            return ctypes.string_at(made.data, made.size)
        finally:
            kernel.LocalFree(ctypes.cast(made.data, ctypes.c_void_p))

    def _lock(data: bytes) -> bytes:
        return _windows_crypt("CryptProtectData", data)

    def _unlock(data: bytes) -> bytes:
        return _windows_crypt("CryptUnprotectData", data)

else:
    # Only for development and tests. The file is readable by its owner alone.
    def _lock(data: bytes) -> bytes:
        return data

    def _unlock(data: bytes) -> bytes:
        return data

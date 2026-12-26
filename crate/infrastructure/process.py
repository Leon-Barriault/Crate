"""Whether another program still runs. Windows keeps its files locked until it ends."""

from __future__ import annotations

import os
import sys

if sys.platform == "win32":
    import ctypes
    from ctypes import wintypes

    SYNCHRONIZE = 0x00100000
    STILL_RUNNING = 0x102

    def is_running(number: int) -> bool:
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

else:

    def is_running(number: int) -> bool:
        try:
            os.kill(number, 0)
        except ProcessLookupError:
            return False
        except PermissionError:
            return True
        return True

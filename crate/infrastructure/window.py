"""The window of Crate: a browser window without tabs and address bar."""

from __future__ import annotations

import logging
import os
import subprocess
import sys
import webbrowser
from pathlib import Path

log = logging.getLogger(__name__)

SIZE = "1240,820"
# Edge comes with Windows. Chrome is as good. To a 32-bit program, PROGRAMFILES is
# the folder for 32-bit programs, and only PROGRAMW6432 names the other one.
PROGRAMS = ("PROGRAMFILES(X86)", "PROGRAMFILES", "PROGRAMW6432")
BROWSERS = (
    *((folder, r"Microsoft\Edge\Application\msedge.exe") for folder in PROGRAMS),
    *((folder, r"Google\Chrome\Application\chrome.exe") for folder in PROGRAMS),
    ("LOCALAPPDATA", r"Google\Chrome\Application\chrome.exe"),
)


def open_window(address: str) -> None:
    if not _is_wanted():
        return
    for variable, path in BROWSERS:
        browser = Path(os.environ.get(variable, ""), path)
        if os.environ.get(variable) and browser.is_file():
            subprocess.Popen(  # noqa: S603 - a browser at a known place, our own address
                [str(browser), f"--app={address}", f"--window-size={SIZE}"]
            )
            return
    webbrowser.open(address)


def open_page(address: str) -> None:
    """A page of someone else, in the browser the person uses."""
    if _is_wanted():
        webbrowser.open(address)


def _is_wanted() -> bool:
    """A check of the whole app can do without windows."""
    return os.environ.get("CRATE_WINDOW") != "none"


def say(title: str, text: str) -> None:
    """A message when there is no window to show it in."""
    log.error("%s: %s", title, text)
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, text, title, 0x10)

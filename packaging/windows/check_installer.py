#!/usr/bin/env python3
"""Install, open, update and remove Crate on a Windows that has never seen it.

    python packaging/windows/check_installer.py dist/Crate-Setup-0.1.0-64-bit.exe

This is for a clean computer, such as the ones that GitHub lends. Where Crate is
installed already, it refuses to run. The Plex server and the player are simulated.
"""

from __future__ import annotations

import ctypes
import http.client
import json
import os
import subprocess
import sys
import tempfile
import time
import winreg
from collections.abc import Callable
from ctypes import wintypes
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(Path(__file__).parent)]

import build  # noqa: E402

from crate import __version__  # noqa: E402
from tests.simulated_plex import Plex  # noqa: E402

LOCAL = Path(os.environ["LOCALAPPDATA"])
APP, REMEMBERED = LOCAL / "Programs" / "Crate", LOCAL / "Crate"
NOTE, LOG = REMEMBERED / "running.json", REMEMBERED / "crate.log"
START_MENU = Path(os.environ["APPDATA"], "Microsoft/Windows/Start Menu/Programs/Crate.lnk")
ENTRY = (
    r"Software\Microsoft\Windows\CurrentVersion\Uninstall"
    r"\{5B0C7F5E-2C0B-4B7B-9C53-6D1B7E0B9A41}_is1"
)
QUIETLY = ("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART")
CANNOT_GO_ON = 7  # what Inno Setup answers when "Preparing to install" says no
TOPICS = {"status", "library", "player", "shelf", "jobs"}
WM_GETTEXT, BM_CLICK = 0x000D, 0x00F5


def check(condition: object, otherwise: str) -> None:
    if not condition:
        raise SystemExit(f"FAIL {otherwise}")


def until[T](question: Callable[[], T], otherwise: str, seconds: float = 60) -> T:
    end = time.monotonic() + seconds
    while not (answer := question()):
        check(time.monotonic() < end, otherwise)
        time.sleep(0.2)
    return answer


def run(program: Path | str, *arguments: str) -> int:
    return subprocess.run([program, *arguments], timeout=300, check=False).returncode  # noqa: S603


def install(installer: Path) -> int:
    """Run the installer. When it fails, its own log says why."""
    log = Path(tempfile.gettempdir(), "crate-installer.log")
    log.unlink(missing_ok=True)
    code = run(installer, *QUIETLY, f"/LOG={log}")
    if code:
        print(f"The installer answered {code}. The end of its log:")
        print(*log.read_text("utf-8-sig", errors="replace").splitlines()[-25:], sep="\n   ")
    return code


def signature(path: Path, publisher: str) -> None:
    """The file is signed, and Windows trusts that signature."""
    found = answer_of(
        "powershell", "-NoProfile", "-Command",
        f"$s = Get-AuthenticodeSignature '{path}';"
        "\"$($s.Status) $($s.SignerCertificate.Subject)\"",
    )  # fmt: skip
    check(found.startswith("Valid") and publisher in found, f"{path.name}: {found}")


def answer_of(program: Path | str, *arguments: str) -> str:
    return subprocess.run(  # noqa: S603
        [program, *arguments], capture_output=True, text=True, timeout=120, check=True
    ).stdout.strip()


def entry(name: str) -> str | None:
    """What the list of installed apps knows about Crate."""
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, ENTRY) as key:
            return winreg.QueryValueEx(key, name)[0]
    except FileNotFoundError:
        return None


def press(button: str) -> bool:
    """Press a button in a question about Crate, as a person does."""
    user32 = ctypes.WinDLL("user32")
    user32.SendMessageW.argtypes = [
        wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPVOID
    ]  # fmt: skip
    visitor = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    user32.EnumWindows.argtypes = [visitor, wintypes.LPARAM]
    user32.EnumChildWindows.argtypes = [wintypes.HWND, visitor, wintypes.LPARAM]
    pressed = []

    def words(handle: int) -> str:
        text = ctypes.create_unicode_buffer(200)
        user32.SendMessageW(handle, WM_GETTEXT, len(text), text)
        return text.value.replace("&", "")

    @visitor
    def look_at_part(handle: int, _: int) -> bool:
        if words(handle) == button:
            pressed.append(handle)
        return True

    @visitor
    def look_at_window(handle: int, _: int) -> bool:
        title = ctypes.create_unicode_buffer(200)
        user32.GetWindowTextW(wintypes.HWND(handle), title, len(title))
        if "Crate" in title.value and user32.IsWindowVisible(wintypes.HWND(handle)):
            user32.EnumChildWindows(handle, look_at_part, 0)
        return True

    user32.EnumWindows(look_at_window, 0)
    for handle in pressed:
        user32.SendMessageW(handle, BM_CLICK, 0, None)
    return bool(pressed)


def address() -> str | None:
    """Where the open Crate is. It says so in its note, and empties it at the end."""
    try:
        return json.loads(NOTE.read_text("utf-8")).get("address")
    except (OSError, ValueError):
        return None


def how_many() -> int:
    """How many of the installed Crate run."""
    program = APP / "python/pythonw.exe"
    count = f"@(Get-Process pythonw -ErrorAction Ignore | Where-Object Path -eq '{program}').Count"
    return int(answer_of("powershell", "-NoProfile", "-Command", count))


class Crate:
    """The Crate that is open, asked in the way its own page asks."""

    def __init__(self) -> None:
        # As an impatient person opens it: twice, with the entry in the Start menu.
        os.startfile(START_MENU)  # noqa: S606
        os.startfile(START_MENU)  # noqa: S606
        parts = urlsplit(until(address, "Crate does not start"))
        self._port, self._cookie = parts.port, f"crate_key={parts.query.removeprefix('key=')}"
        until(lambda: how_many() == 1, "there is more than one Crate")

    def _ask(self, method: str, path: str, body: dict | None = None):
        connection = http.client.HTTPConnection("127.0.0.1", self._port, timeout=30)
        headers = {"Cookie": self._cookie, "Content-Type": "application/json"}
        connection.request(method, path, json.dumps(body or {}), headers)
        reply = connection.getresponse()
        check(reply.status == 200, f"{path} was answered with {reply.status}")
        return reply

    def do(self, action: str, **body: object) -> None:
        self._ask("POST", f"/api/{action}", body).read()

    def now(self) -> dict:
        """The state of everything, as the page is told when it opens."""
        found, topic = {}, ""
        reply = self._ask("GET", "/api/events")
        while found.keys() != TOPICS:
            name, _, value = reply.readline().decode("utf-8").strip().partition(": ")
            if name == "event":
                topic = value
            elif name == "data":
                found[topic] = json.loads(value)
        reply.close()
        return found

    def is_ready(self) -> bool:
        return self.now()["status"]["state"] == "ready"

    def is_copying(self) -> bool:
        return any(job["state"] in {"queued", "working"} for job in self.now()["jobs"])


def main(installer: Path) -> int:
    check(not any(p.exists() for p in (APP, REMEMBERED, START_MENU)), "Crate is here already")
    bits = "64" if "64-bit" in installer.name else "32"
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        music = Path(folder, "player", "Music")
        music.mkdir(parents=True)
        (music / "mine.mp3").write_bytes(b"not from Crate")
        plex = Plex()
        os.environ.update(
            CRATE_WINDOW="none",
            CRATE_PLEX_TV=plex.address,
            CRATE_PLAYERS=str(music.parent),
            CRATE_CONVERT="server",
        )

        def songs() -> int:
            return sum(path.suffix in {".flac", ".mp3"} for path in music.rglob("*"))

        check(install(installer) == 0, "the installer failed")
        check(START_MENU.exists(), "Crate is not in the Start menu")
        check(entry("DisplayName") == "Crate", "Crate is not in the list of apps")
        check(entry("DisplayVersion") == __version__, "the list of apps has another version")
        about = (
            "import struct, platform; print(struct.calcsize('P') * 8, platform.python_version())"
        )
        inside = answer_of(APP / "python/python.exe", "-c", about)
        check(inside == f"{bits} {build.PYTHON}", f"the wrong Python is inside: {inside}")
        signer = answer_of(
            "powershell", "-NoProfile", "-Command",
            f"$s = Get-AuthenticodeSignature '{APP / 'python/pythonw.exe'}';"
            "\"$($s.Status) $($s.SignerCertificate.Subject)\"",
        )  # fmt: skip
        check(signer.startswith("Valid") and "Python Software Foundation" in signer, signer)
        if os.environ.get("CRATE_SIGNED") == "1":
            signature(installer, "SignPath Foundation")
            signature(APP / "unins000.exe", "SignPath Foundation")
            print("ok   the installer and the uninstaller are signed by SignPath Foundation")
        print("ok   it installs, with a Python that is signed by its makers")

        crate = Crate()
        crate.do("sign-in")
        until(crate.is_ready, "the music does not appear")
        crate.do("copy", album="110")
        crate.do("copy", album="120")
        until(lambda: songs() == 19 and not crate.is_copying(), "the albums do not arrive")
        check("crate: ready" in LOG.read_text("utf-8"), "Crate does not write its log")
        print("ok   it opens from the Start menu, signs in, and copies two albums")

        (APP / "crate/old.py").touch()
        (APP / "python/old.dll").touch()
        settings = (REMEMBERED / "settings.json").read_bytes()
        check(install(installer) == 0, "the update failed")
        check(not address() and how_many() == 0, "the older Crate is still open")
        left = [str(path) for path in APP.rglob("old.*")]
        check(not left, f"files of the older version are left: {left}")
        check((REMEMBERED / "settings.json").read_bytes() == settings, "the settings changed")
        crate = Crate()
        until(crate.is_ready, "after the update, Crate wants a new sign-in")
        print("ok   an update closes the older Crate, and keeps the sign-in")

        plex.bytes_per_second = 20_000
        crate.do("copy", album="100")
        until(crate.is_copying, "nothing is copied")
        code = install(installer)
        check(code == CANNOT_GO_ON, f"it installed over a Crate that is copying ({code})")
        check(run(entry("UninstallString").strip('"'), *QUIETLY) != 0, "it was removed anyway")
        check(crate.is_copying() and START_MENU.exists(), "the copy was disturbed")
        plex.bytes_per_second = 0
        until(lambda: songs() == 32 and not crate.is_copying(), "the album does not arrive")
        print("ok   a Crate that is copying is left alone")

        check(run(entry("UninstallString").strip('"'), *QUIETLY) == 0, "the removal failed")
        until(lambda: not APP.exists(), f"left behind: {list(APP.rglob('*'))[:5]}", 30)
        check(not START_MENU.exists(), "Crate is still in the Start menu")
        check(entry("DisplayName") is None, "Crate is still in the list of apps")
        check((REMEMBERED / "settings.json").exists(), "the sign-in is gone without a question")
        check(songs() == 32, "songs are missing on the player")
        print("ok   it is removed, and the music stays")

        check(install(installer) == 0, "it cannot be installed again")
        # This program ends before the question comes: it makes room for its own removal.
        check(run(entry("UninstallString").strip('"'), "/SILENT") == 0, "the removal failed")
        until(lambda: press("Yes"), "it does not ask about the sign-in")

        def is_forgotten() -> bool:
            press("Yes")  # once more, in case Windows was not listening
            return not REMEMBERED.exists() and not APP.exists()

        until(is_forgotten, "the sign-in is not forgotten", 30)
        check(songs() == 32, "songs are missing on the player")
        print("ok   whoever says so is forgotten, and the music stays")
        plex.close()
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    raise SystemExit(main(Path(sys.argv[1]).resolve()))

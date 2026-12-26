"""Start Crate, or bring back the one that is already running.

With --quit it asks the one that is running to end, and says whether it did. The
installer needs that, because Windows does not replace files that are in use.
"""

from __future__ import annotations

import hashlib
import http.client
import json
import logging
import os
import sys
import time
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlsplit

from . import i18n
from .factory import build
from .infrastructure import process, window
from .infrastructure.settings import data_folder

log = logging.getLogger("crate")

NOTE = "running.json"  # where the Crate that is open can be found
LOCK = "running.lock"  # held by the Crate that is open, or just opening
PATIENCE = 15.0  # seconds for a Crate that is just opening


def main() -> int:
    if sys.version_info < (3, 12):  # noqa: UP036 - said in words instead of a stack trace
        window.say("Crate", "Python 3.12+")
        return 1
    home = data_folder()
    if "--quit" in sys.argv[1:]:
        return _quit(home)
    home.mkdir(parents=True, exist_ok=True)
    _write_log(home / "crate.log")
    try:
        with process.Lock(home / LOCK) as lock:
            _open(home, lock)
    except Exception:
        log.exception("Crate cannot run")
        language = i18n.preferred(os.environ.get("LANG"))
        window.say("Crate", i18n.text(language, "error_start", path=home / "crate.log"))
        return 1
    return 0


def _quit(home: Path) -> int:
    """0 when no Crate is open any more, 1 when it is copying."""
    if not home.exists():
        return 0
    with process.Lock(home / LOCK) as lock:
        other = _another(home / NOTE, lock)
        return 0 if not other or _makes_room(other, home / NOTE) else 1


def _open(home: Path, lock: process.Lock) -> None:
    note = home / NOTE
    while other := _another(note, lock):
        if _read(note).get("code") == _code() or not _makes_room(other, note):
            window.open_window(other)
            return
    crate = build(home)
    _write(note, {"address": crate.address, "code": _code(), "process": os.getpid()})
    crate.start()
    if os.environ.get("CRATE_WINDOW") != "none":
        window.open_window(crate.address)
    log.info("ready")
    try:
        crate.run()
    except KeyboardInterrupt:
        log.info("stopped by hand")
    crate.stop()
    _write(note, {})
    log.info("closed")


def _write_log(path: Path) -> None:
    handler = RotatingFileHandler(path, maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])


def _write(note: Path, facts: dict) -> None:
    """Only this user can read it: it carries the key of the window.

    It is written in place. Windows does not replace or delete a file that another
    Crate is reading at this moment.
    """
    with os.fdopen(os.open(note, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as file:
        json.dump(facts, file)


def _read(note: Path) -> dict:
    """What the note says. Nothing, when it is only half written."""
    try:
        facts = json.loads(note.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return facts if isinstance(facts, dict) else {}


def _code() -> str:
    """Changes with every update of the files that Crate is made of."""
    digest = hashlib.sha256()
    root = Path(__file__).parent
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix != ".pyc"):
        about = path.stat()
        digest.update(f"{path.relative_to(root)} {about.st_size} {about.st_mtime_ns}\n".encode())
    return digest.hexdigest()


def _another(note: Path, lock: process.Lock) -> str | None:
    """The address of the Crate that is open. One that is just opening gets some time.

    Without another one, the lock is ours, and so is the note.
    """
    until = time.monotonic() + PATIENCE
    while time.monotonic() < until:
        is_ours = lock.take()
        address = _read(note).get("address")
        if _answers(address):
            return address
        if is_ours:
            return None
        time.sleep(0.05)
    log.warning("another Crate has the lock, but it does not answer")
    return None


def _makes_room(address: str, note: Path) -> bool:
    """Ask another Crate to end, and wait until it has. It refuses while it is copying."""
    number = _read(note).get("process")
    parts = urlsplit(address)
    headers = {"Content-Type": "application/json", "Cookie": f"crate_key={parts.query[4:]}"}
    connection = http.client.HTTPConnection("127.0.0.1", parts.port, timeout=5)
    try:
        connection.request("POST", "/api/leave", "{}", headers)
        if connection.getresponse().status != 200:
            return False
    except (OSError, http.client.HTTPException):
        return False
    finally:
        connection.close()

    def is_there() -> bool:
        # It stops answering a moment before Windows lets go of its files.
        if isinstance(number, int) and number != os.getpid():
            return process.is_running(number)
        return _answers(address)

    for _ in range(200):
        if not is_there():
            return True
        time.sleep(0.05)
    return False


def _answers(address: object) -> bool:
    """Whether a Crate is at this address, and knows its key."""
    try:
        parts = urlsplit(address)
        if parts.scheme != "http" or parts.hostname != "127.0.0.1":
            return False
        connection = http.client.HTTPConnection("127.0.0.1", parts.port, timeout=2)
        try:
            connection.request("GET", f"/?{parts.query}")
            reply = connection.getresponse()
            # Only the right key gets a redirect. Anything else is not our Crate.
            return reply.status == 303 and reply.headers.get("Server", "").startswith("Crate")
        finally:
            connection.close()
    except (OSError, ValueError, TypeError, AttributeError, http.client.HTTPException):
        return False


if __name__ == "__main__":
    raise SystemExit(main())

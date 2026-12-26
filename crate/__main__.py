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


def main() -> int:
    if sys.version_info < (3, 12):  # noqa: UP036 - said in words instead of a stack trace
        window.say("Crate", "Python 3.12+")
        return 1
    home = data_folder()
    running = home / "running.json"
    older = _already_running(running)
    if "--quit" in sys.argv[1:]:
        return 0 if not older or _makes_room(older, running) else 1
    home.mkdir(parents=True, exist_ok=True)
    _write_log(home / "crate.log")
    if older and (_note(running).get("code") == _code() or not _makes_room(older, running)):
        window.open_window(older)
        return 0
    try:
        crate = build(home)
        _remember(running, crate.address)
        crate.start()
        if os.environ.get("CRATE_WINDOW") != "none":
            window.open_window(crate.address)
        log.info("ready")
        try:
            crate.run()
        except KeyboardInterrupt:
            log.info("stopped by hand")
        crate.stop()
        if _note(running).get("address") == crate.address:  # not the one of a newer Crate
            running.unlink(missing_ok=True)
        log.info("closed")
    except Exception:
        log.exception("Crate cannot run")
        language = i18n.preferred(os.environ.get("LANG"))
        window.say("Crate", i18n.text(language, "error_start", path=home / "crate.log"))
        return 1
    return 0


def _write_log(path: Path) -> None:
    handler = RotatingFileHandler(path, maxBytes=500_000, backupCount=1, encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logging.basicConfig(level=logging.INFO, handlers=[handler])


def _remember(path: Path, address: str) -> None:
    """Only this user can read it: it carries the key of the window."""
    path.unlink(missing_ok=True)
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as file:
        json.dump({"address": address, "code": _code(), "process": os.getpid()}, file)


def _note(path: Path) -> dict:
    try:
        note = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return note if isinstance(note, dict) else {}


def _code() -> str:
    """Changes with every update of the files that Crate is made of."""
    digest = hashlib.sha256()
    root = Path(__file__).parent
    for path in sorted(p for p in root.rglob("*") if p.is_file() and p.suffix != ".pyc"):
        about = path.stat()
        digest.update(f"{path.relative_to(root)} {about.st_size} {about.st_mtime_ns}\n".encode())
    return digest.hexdigest()


def _makes_room(address: str, note: Path) -> bool:
    """Ask another Crate to end, and wait until it has. It refuses while it is copying."""
    number = _note(note).get("process")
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
    for _ in range(200):
        # It stops answering a moment before Windows lets go of its files.
        ended = (
            not isinstance(number, int) or number == os.getpid() or not process.is_running(number)
        )
        if ended and not _already_running(note):
            return True
        time.sleep(0.05)
    return False


def _already_running(path: Path) -> str | None:
    """The address of a Crate that answers, or None."""
    try:
        address = _note(path)["address"]
        parts = urlsplit(address)
        if parts.scheme != "http" or parts.hostname != "127.0.0.1":
            return None
        connection = http.client.HTTPConnection("127.0.0.1", parts.port, timeout=2)
        try:
            connection.request("GET", f"/?{parts.query}")
            reply = connection.getresponse()
            # Only the right key gets a redirect. Anything else is not our Crate.
            ours = reply.status == 303 and reply.headers.get("Server", "").startswith("Crate")
            return address if ours else None
        finally:
            connection.close()
    except (OSError, ValueError, KeyError, TypeError, AttributeError, http.client.HTTPException):
        return None


if __name__ == "__main__":
    raise SystemExit(main())

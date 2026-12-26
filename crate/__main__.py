"""Start Crate, or bring back the one that is already running."""

from __future__ import annotations

import http.client
import json
import logging
import os
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path
from urllib.parse import urlsplit

from . import i18n
from .factory import build
from .infrastructure import window
from .infrastructure.settings import data_folder

log = logging.getLogger("crate")


def main() -> int:
    if sys.version_info < (3, 12):  # noqa: UP036 - said in words instead of a stack trace
        window.say("Crate", "Python 3.12+")
        return 1
    home = data_folder()
    home.mkdir(parents=True, exist_ok=True)
    _write_log(home / "crate.log")
    running = home / "running.json"
    if address := _already_running(running):
        window.open_window(address)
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
        json.dump({"address": address}, file)


def _already_running(path: Path) -> str | None:
    """The address of a Crate that answers, or None."""
    try:
        address = json.loads(path.read_text(encoding="utf-8"))["address"]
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

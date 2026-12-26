"""The composition root: chooses the adapters and wires them together."""

from __future__ import annotations

import logging
import os
import platform
import secrets
import sys
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path

from . import __version__
from .api.routes import Routes
from .api.server import LocalServer
from .application.copying import CopyQueue
from .application.player import Player
from .application.session import Session
from .infrastructure import window
from .infrastructure.drives.folders import FolderDrives
from .infrastructure.events import Bulletin
from .infrastructure.player_files import PlayerDisk
from .infrastructure.plex.cloud import PLEX_TV, PlexCloud
from .infrastructure.plex.finder import PlexFinder
from .infrastructure.plex.http import Client
from .infrastructure.plex.identity import Identity
from .infrastructure.settings import SettingsFile
from .infrastructure.sound import ffmpeg
from .infrastructure.sound.maker import Workshop
from .ports import Drives

log = logging.getLogger(__name__)

PORT = 41795  # a fixed address lets the browser remember covers and window size
LOOK_EVERY = 1.5  # seconds between two looks at the drives
LEAVE_AFTER = 20  # looks without a window before Crate ends


@dataclass
class Crate:
    """Everything that runs while the window is open."""

    server: LocalServer
    session: Session
    player: Player
    queue: CopyQueue
    news: Bulletin
    leaving: threading.Event

    @property
    def address(self) -> str:
        """Where the window opens. Carries the key, so it is never logged."""
        return f"{self.server.address}/?key={self.server.key}"

    def start(self) -> None:
        self.player.look()
        threading.Thread(target=self.server.serve_forever, args=(0.1,), daemon=True).start()
        threading.Thread(target=self.queue.run, daemon=True).start()
        self.session.start()

    def run(self) -> None:
        """Watch the drives until the window is closed and nothing is copied."""
        alone = 0
        while alone < LEAVE_AFTER and not self.leaving.wait(LOOK_EVERY):
            try:
                self.player.look()
            except Exception:
                log.exception("looking at the drives failed")
            alone = 0 if self.server.pages or self.queue.is_busy() else alone + 1

    def stop(self) -> None:
        self.queue.close()
        self.news.close()
        self.server.shutdown()
        self.server.server_close()


def build(home: Path, port: int = PORT) -> Crate:
    """Crate for this computer. Tests replace the outside world with settings."""
    settings, news = SettingsFile(home / "settings.json"), Bulletin()
    if not settings.get("client"):
        settings.put(client=str(uuid.uuid4()))
    identity = Identity(
        client=settings.get("client"),
        version=__version__,
        device=platform.node() or "Crate",
        platform=platform.system() or "Windows",
    )
    client = Client()
    cloud = PlexCloud(identity, os.environ.get("CRATE_PLEX_TV", PLEX_TV))
    session = Session(cloud, PlexFinder(client, identity), settings, news)
    files = PlayerDisk()
    player = Player(_drives(), files, settings, news)
    converter = None if os.environ.get("CRATE_CONVERT") == "server" else ffmpeg.find()
    workshop = Workshop(home / "work", converter)
    queue = CopyQueue(session, player, files, workshop, settings, news)
    leaving = threading.Event()
    routes = Routes(
        session, player, queue, settings, news, window.open_page, leaving.set, __version__
    )
    key = secrets.token_urlsafe(32)
    try:
        server = LocalServer(port, key, routes)
    except OSError:
        server = LocalServer(0, key, routes)  # someone else has the usual address
    return Crate(server, session, player, queue, news, leaving)


def _drives() -> Drives:
    folders = os.environ.get("CRATE_PLAYERS")
    if folders or sys.platform != "win32":
        capacity = int(os.environ.get("CRATE_CAPACITY", "62100000000"))
        return FolderDrives([Path(f) for f in (folders or "").split(os.pathsep) if f], capacity)
    from .infrastructure.drives.windows import WindowsDrives

    return WindowsDrives()

"""Stand-ins for the outside world, for the tests of the use cases."""

from __future__ import annotations

import threading
from dataclasses import dataclass, field

from crate.domain.errors import NotSignedIn, PlayerAway, ServerAway, Stopped
from crate.domain.music import (
    Album,
    AlbumPage,
    Found,
    Library,
    Playlist,
    PlaylistPage,
    PlaylistSong,
    Song,
    SoundFile,
)
from crate.domain.shelf import FoundSong, Shelf
from crate.ports import Drive, ServerCard, Ticket


def flac(size=1_000_000):
    return SoundFile("/part.flac", "flac", "flac", 900, size)


def make_playlist(key="9", title="Road trip", items=None, smart=False):
    page = make_page()
    chosen = items or [
        PlaylistSong(f"{key}-{n}", song, page.album, "3") for n, song in enumerate(page.songs, 1)
    ]
    listing = Playlist(
        key, title, cover=f"/playlists/{key}/composite/1", songs=len(chosen), smart=smart
    )
    return PlaylistPage(listing, tuple(chosen))


def make_page(key="1", songs=3, title="Album", artist="Band", size=1_000_000, year=2001):
    album = Album(key, title, artist, year=year, cover=f"/cover/{key}", added=100)
    tracks = tuple(
        Song(f"{key}{n}", f"Song {n}", artist, n, 1, 200.0, (flac(size),))
        for n in range(1, songs + 1)
    )
    return AlbumPage(album, tracks)


class FakeSettings:
    def __init__(self, **values):
        self.values, self.secrets = dict(values), {}

    def get(self, name, default=None):
        value = self.values.get(name)
        return default if value is None else value

    def put(self, **values):
        self.values.update(values)

    def secret(self, name):
        return self.secrets.get(name)

    def keep_secret(self, name, value):
        self.secrets[name] = value


class FakeNews:
    def __init__(self):
        self.told = []

    def tell(self, *topics):
        self.told.extend(topics)


class FakeAccount:
    def __init__(self, cards=()):
        self.cards = list(cards)
        self.answers = []  # what accepted() says, in order
        self.away = False
        self.left = []

    def begin(self):
        return Ticket("7", "code", "https://plex.example/auth#code")

    def accepted(self, ticket):
        answer = self.answers.pop(0) if self.answers else None
        if isinstance(answer, Exception):
            raise answer
        return answer

    def person(self, token):
        if self.away:
            raise ServerAway("plex.tv")
        if token == "revoked":
            raise NotSignedIn
        return "Léon"

    def servers(self, token):
        return self.cards

    def leave(self, token):
        self.left.append(token)


MUSIC = Library("3", "Music")


class FakeServer:
    def __init__(self, id="s", name="Maison", pages=(), libraries=(MUSIC,)):
        self.id, self.name = id, name
        self.pages = {page.album.key: page for page in pages}
        self.music = list(libraries)
        self.away = False
        self.words: dict[str, str | None] = {}
        self.lyrics_fail: set[str] = set()

    def _answer(self, value):
        if self.away:
            raise ServerAway(self.name)
        return value

    def libraries(self):
        return self._answer(self.music)

    def albums(self, library):
        return self._answer([page.album for page in self.pages.values()])

    def album(self, key):
        return self._answer(self.pages[key])

    def playlists(self):
        return self._answer(list(getattr(self, "lists", [])))

    def playlist(self, key):
        for page in getattr(self, "lists", []):
            if page.playlist.key == key:
                return self._answer(page)
        raise KeyError(key)

    def search(self, library, words):
        return self._answer(Found())

    def picture(self, path, size):
        return self._answer(b"jpeg")

    def lyrics(self, song):
        if song.key in self.lyrics_fail:
            raise ServerAway(self.name)
        return self._answer(self.words.get(song.key))


class FakeFinder:
    def __init__(self, *servers):
        self.servers = {server.id: server for server in servers}
        self.asked = []

    def reach(self, card):
        self.asked.append(card)
        server = self.servers.get(card.id)
        if server is None or server.away:
            raise ServerAway(card.name)
        return server


def card(server, token="server-token"):
    return ServerCard(server.id, server.name, token, ("https://a:1",))


@dataclass
class FakePiece:
    size: int
    text: str
    kept: list = field(default_factory=list)

    def discard(self):
        self.kept.remove(self)


class FakeMaker:
    """Makes songs, except the ones it was told to fail on."""

    def __init__(self):
        self.made, self.kept, self.fail = [], [], {}
        self.hold = None  # an event that every song waits for
        self.started = threading.Event()

    def make(self, server, song, recipe, tags, cover, progress, stop):
        self.started.set()
        while self.hold and not self.hold.wait(0.01):
            if stop():
                raise Stopped
        if song.key in self.fail:
            raise self.fail[song.key]
        if server.away:
            raise ServerAway(server.name)
        progress(1.0)
        piece = FakePiece(recipe.size, f"{song.title}|{recipe.kbps}|{tags.number}", self.kept)
        self.kept.append(piece)
        self.made.append(song.key)
        return piece


class FakeDrives:
    def __init__(self, *drives):
        self.drives, self.ejected = list(drives), []

    def plugged_in(self):
        return list(self.drives)

    def eject(self, drive):
        self.ejected.append(drive.id)
        self.drives = [d for d in self.drives if d.id != drive.id]
        return True


class FakeFiles:
    """Disks in memory. A disk can be pulled out in the middle of a song."""

    def __init__(self, drives):
        self.drives = drives
        self.disks: dict[str, dict[str, str]] = {}
        self.records: dict[str, dict] = {}
        self.order: list[str] = []
        self.on_put = None

    def _disk(self, drive):
        if drive.id not in {d.id for d in self.drives.drives}:
            raise PlayerAway
        return self.disks.setdefault(drive.id, {})

    def shelf(self, drive):
        self._disk(drive)
        return Shelf.from_dict(self.records.get(drive.id))

    def save(self, drive, shelf):
        self._disk(drive)
        self.records[drive.id] = shelf.to_dict()

    def names(self, drive, folder):
        return {p.rpartition("/")[2] for p in self._disk(drive) if p.rpartition("/")[0] == folder}

    def put_text(self, drive, path, text):
        disk = self._disk(drive)
        disk[path] = text
        self.order.append(path)
        return len(text.encode("utf-8"))

    def put(self, drive, piece, path, progress, stop):
        disk = self._disk(drive)
        disk[path] = "half"
        progress(0.5)
        if self.on_put:
            self.on_put(path)
        disk = self._disk(drive)
        if stop():
            raise Stopped
        disk[path] = piece.text
        self.order.append(path)
        progress(1.0)
        return piece.size

    def remove(self, drive, paths):
        disk = self._disk(drive)
        for path in paths:
            disk.pop(path, None)

    def songs(self, drive):
        disk = self._disk(drive).items()
        return [FoundSong(path, len(text)) for path, text in disk if not path.endswith(".lrc")]


def drive(id="p1", free=50_000_000, total=100_000_000, letter="F:"):
    return Drive(id, "/player", "", letter, total, free)


def at_once(task):
    """Run what would be in the background right now."""
    task()

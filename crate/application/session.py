"""Signing in once, and staying connected to the right server and library."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass

from ..domain.errors import CrateError, NotSignedIn, ServerAway
from ..domain.music import Album, AlbumPage, Found, Library, Playlist, PlaylistPage
from ..ports import Account, MusicServer, News, ServerCard, ServerFinder, Settings, Ticket

log = logging.getLogger(__name__)

SIGN_IN_LIMIT = 15 * 60  # seconds a person may take in the browser
ASK_EVERY = 1.0
RETRY_EVERY = 8.0


@dataclass(frozen=True)
class Choice:
    """One music library on one server."""

    server: str
    server_name: str
    library: str
    title: str


def in_background(task: Callable[[], None]) -> None:
    threading.Thread(target=task, daemon=True).start()


class Session:
    """The states: signed_out, signing_in, connecting, choosing, ready, away."""

    def __init__(
        self,
        account: Account,
        finder: ServerFinder,
        settings: Settings,
        news: News,
        run: Callable[[Callable[[], None]], None] = in_background,
        sleep: Callable[[float], None] = time.sleep,
    ) -> None:
        self._account, self._finder = account, finder
        self._settings, self._news = settings, news
        self._run, self._sleep = run, sleep
        self._lock = threading.RLock()
        self._attempt = 0  # an older attempt must not overwrite a newer one
        self._ticket: Ticket | None = None
        self._server: MusicServer | None = None
        self._albums: list[Album] = []
        self._playlists: list[Playlist] = []
        self.state = "signed_out"
        self.person = ""
        self.server_name = ""
        self.library: Library | None = None
        self.choices: list[Choice] = []
        self.error: CrateError | None = None

    # ---- signing in

    def start(self) -> None:
        """Pick up where the last visit ended."""
        if self._settings.secret("token"):
            self.person = self._settings.get("person", "")
            self.server_name = self._settings.get("server_name", "")
            self.reconnect()
        self._news.tell("status")

    def sign_in(self) -> str:
        """The address where the person says yes to Plex."""
        ticket = self._account.begin()
        with self._lock:
            self._attempt += 1
            attempt = self._attempt
            self._ticket, self.error = ticket, None
            self.state = "signing_in"
        self._news.tell("status")
        self._run(lambda: self._wait_for_yes(ticket, attempt))
        return ticket.url

    def stop_signing_in(self) -> None:
        with self._lock:
            if self.state == "signing_in":
                self._attempt += 1
                self.state, self._ticket = "signed_out", None
        self._news.tell("status")

    def sign_out(self) -> None:
        token = self._settings.secret("token")
        with self._lock:
            self._attempt += 1
            self._forget()
        self._news.tell("status")
        if token:
            try:
                self._account.leave(token)
            except CrateError as error:
                log.info("plex.tv was not told about the sign-out: %s", error.key)

    def _wait_for_yes(self, ticket: Ticket, attempt: int) -> None:
        for _ in range(int(SIGN_IN_LIMIT / ASK_EVERY)):
            if attempt != self._attempt:
                return
            try:
                token = self._account.accepted(ticket)
            except CrateError as error:
                # A lost connection is worth another try. An expired code is not.
                if error.key != "error_server_away":
                    self._fail(attempt, "signed_out", error)
                    return
                token = None
            if token:
                self._settings.keep_secret("token", token)
                self._connect(attempt)
                return
            self._sleep(ASK_EVERY)
        self._fail(attempt, "signed_out", CrateError("error_sign_in_expired"))

    # ---- finding the server

    def reconnect(self) -> None:
        with self._lock:
            self._attempt += 1
            attempt = self._attempt
            self.state, self.error = "connecting", None
        self._news.tell("status")
        self._run(lambda: self._connect(attempt))

    def choose(self, server: str, library: str) -> None:
        """Remember which music to show."""
        choice = next((c for c in self.choices if (c.server, c.library) == (server, library)), None)
        if choice is None:
            raise CrateError("error_not_found")
        self._settings.put(server=server, server_name=choice.server_name, library=library)
        self.reconnect()

    def ask_again(self) -> None:
        """Show every library, so that another one can be chosen."""
        self._settings.put(server=None, library=None)
        self.reconnect()

    def _connect(self, attempt: int) -> None:
        try:
            self._connect_once(attempt)
        except NotSignedIn as error:
            with self._lock:
                if attempt == self._attempt:
                    self._forget()
                    self.error = error
            self._news.tell("status")
        except ServerAway as error:
            self._fail(attempt, "away", error)
            self._run(lambda: self._try_later(attempt))
        except CrateError as error:
            self._fail(attempt, "away", error)

    def _try_later(self, attempt: int) -> None:
        self._sleep(RETRY_EVERY)
        with self._lock:
            waiting = attempt == self._attempt and self.state == "away"
        if waiting:
            self._connect(attempt)

    def _connect_once(self, attempt: int) -> None:
        token = self._settings.secret("token")
        if not token:
            raise NotSignedIn
        cards = self._cards(token)
        wanted = self._settings.get("server")
        if wanted:
            cards = [card for card in cards if card.id == wanted] or cards
        servers, away = self._reach(cards)
        if not servers:
            raise away or CrateError("error_no_server")

        choices = [
            Choice(server.id, server.name, library.key, library.title)
            for server in servers
            for library in server.libraries()
        ]
        if not choices:
            raise CrateError("error_no_music", name=servers[0].name)
        saved = (wanted, self._settings.get("library"))
        chosen = [c for c in choices if (c.server, c.library) == saved]
        if not chosen and len(choices) == 1:
            chosen = choices
        if not chosen:
            with self._lock:
                if attempt == self._attempt:
                    self.state, self.choices = "choosing", choices
            self._news.tell("status")
            return

        server = next(s for s in servers if s.id == chosen[0].server)
        albums = server.albums(chosen[0].library)
        playlists = server.playlists()
        with self._lock:
            if attempt != self._attempt:
                return
            self._server, self._albums, self._playlists = server, albums, playlists
            self.library = Library(chosen[0].library, chosen[0].title)
            self.server_name, self.choices = server.name, choices
            self.state, self.error = "ready", None
        self._settings.put(server=server.id, server_name=server.name, library=self.library.key)
        self._news.tell("status", "library")

    def _cards(self, token: str) -> list[ServerCard]:
        """The servers of the account. Without internet, the one used last time."""
        try:
            person = self._account.person(token)
            cards = self._account.servers(token)
        except ServerAway:
            card = self._last_card()
            if card is None:
                raise
            log.info("plex.tv is away; trying the last known addresses")
            return [card]
        self.person = person
        self._settings.put(person=person)
        if not cards:
            raise CrateError("error_no_server")
        return cards

    def _reach(self, cards: list[ServerCard]) -> tuple[list[MusicServer], ServerAway | None]:
        servers: list[MusicServer] = []
        away: ServerAway | None = None
        for card in cards:
            try:
                servers.append(self._finder.reach(card))
            except ServerAway as error:
                away = away or error
                continue
            if len(cards) == 1:
                self._keep_card(card)
        return servers, away

    def _keep_card(self, card: ServerCard) -> None:
        self._settings.put(card={"id": card.id, "name": card.name, "at": list(card.addresses)})
        self._settings.keep_secret("server_token", card.token)

    def _last_card(self) -> ServerCard | None:
        saved, token = self._settings.get("card"), self._settings.secret("server_token")
        if not isinstance(saved, dict) or not token:
            return None
        return ServerCard(saved["id"], saved["name"], token, tuple(saved["at"]))

    # ---- the music

    @property
    def server(self) -> MusicServer:
        server = self._server
        if server is None or self.state != "ready":
            raise ServerAway(self.server_name or "Plex")
        return server

    def albums(self) -> list[Album]:
        return self._albums

    def playlists(self) -> list[Playlist]:
        return self._playlists

    def refresh(self) -> None:
        """Look for new albums, for example when the window comes back."""
        library = self.library
        if self.state != "ready" or library is None:
            return
        albums = self._ask(lambda server: server.albums(library.key))
        playlists = self._ask(lambda server: server.playlists())
        if albums != self._albums or playlists != self._playlists:
            self._albums, self._playlists = albums, playlists
            self._news.tell("library")

    def album(self, key: str) -> AlbumPage:
        return self._ask(lambda server: server.album(key))

    def playlist(self, key: str) -> PlaylistPage:
        return self._ask(lambda server: server.playlist(key))

    def search(self, words: str) -> Found:
        library = self.library
        if library is None or not words.strip():
            return Found()
        return self._ask(lambda server: server.search(library.key, words.strip()))

    def picture(self, path: str, size: int) -> bytes | None:
        return self._ask(lambda server: server.picture(path, size))

    def _ask(self, question):
        """Ask the server. When it went away, say so and keep looking for it."""
        try:
            return question(self.server)
        except (ServerAway, NotSignedIn):
            self.lost()
            raise

    def lost(self) -> None:
        """The server stopped answering: look for it again."""
        if self.state == "ready":
            self.reconnect()

    # ---- inside

    def _forget(self) -> None:
        self.state, self.person, self.server_name = "signed_out", "", ""
        self.library, self.choices, self.error = None, [], None
        self._server, self._albums, self._playlists, self._ticket = None, [], [], None
        self._settings.keep_secret("token", None)
        self._settings.keep_secret("server_token", None)
        self._settings.put(person=None, server=None, server_name=None, library=None, card=None)

    def _fail(self, attempt: int, state: str, error: CrateError) -> None:
        with self._lock:
            if attempt != self._attempt:
                return
            self.state, self.error = state, error
            if isinstance(error, ServerAway) and self.server_name:
                self.error = ServerAway(self.server_name)
        self._news.tell("status")

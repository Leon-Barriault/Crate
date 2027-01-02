"""A whole Crate, with a simulated Plex and a folder for a player."""

from __future__ import annotations

import http.client
import json
import time
from urllib.parse import urlsplit

import pytest

from crate import factory
from crate.infrastructure import window
from tests.simulated_plex import Plex


class Page:
    """Asks what the real page asks, in the same way."""

    def __init__(self, crate) -> None:
        self.crate = crate
        parts = urlsplit(crate.address)
        self.host, self.port = parts.hostname, parts.port
        reply, _ = self.ask("GET", f"/?{parts.query}")
        assert reply.status == 303
        self.cookie = reply.headers["Set-Cookie"].partition(";")[0]

    def ask(self, method, path, body=None, **headers):
        connection = http.client.HTTPConnection(self.host, self.port, timeout=10)
        try:
            if getattr(self, "cookie", None):
                headers.setdefault("Cookie", self.cookie)
            if method == "POST":
                headers.setdefault("Content-Type", "application/json")
            data = json.dumps(body or {}) if method == "POST" else None
            connection.request(method, path, data, headers)
            reply = connection.getresponse()
            return reply, reply.read()
        finally:
            connection.close()

    def get(self, path):
        reply, body = self.ask("GET", f"/api/{path}")
        return json.loads(body) if reply.status == 200 else json.loads(body)["error"]

    def post(self, path, **body):
        reply, answer = self.ask("POST", f"/api/{path}", body)
        answer = json.loads(answer)
        return answer if reply.status == 200 else answer["error"]

    def topic(self, name):
        return self.crate.server.routes.topic(name)

    def wait(self, question, seconds=15):
        until = time.monotonic() + seconds
        while time.monotonic() < until:
            if value := question():
                return value
            time.sleep(0.02)
        raise AssertionError(f"still waiting; {self.topic('status')} {self.topic('jobs')}")

    def sign_in(self):
        self.post("sign-in")
        self.wait(lambda: self.topic("status")["state"] == "ready")

    def copy(self, album, songs=None):
        """Copy, and wait for the end. Returns the finished job."""
        answer = self.post("copy", album=album, **({"songs": songs} if songs else {}))
        return self._job(answer)

    def copy_playlist(self, playlist, songs=None):
        answer = self.post("copy", playlist=playlist, **({"songs": songs} if songs else {}))
        return self._job(answer)

    def _job(self, answer):
        return self.wait(
            lambda: next(
                (
                    job
                    for job in self.topic("jobs")
                    if job["id"] == answer.get("job") and job["state"] in {"done", "failed"}
                ),
                None,
            )
        )


@pytest.fixture
def plex():
    simulated = Plex()
    yield simulated
    simulated.close()
    assert simulated.trouble == []  # no token in an address, none for a stranger


@pytest.fixture
def player(tmp_path):
    folder = tmp_path / "player"
    (folder / "Music").mkdir(parents=True)
    (folder / "Music" / "All Rise.mp3").write_bytes(b"not from Crate")
    return folder


@pytest.fixture
def opened():
    """The pages that Crate opened in the browser of the person."""
    return []


@pytest.fixture
def start(tmp_path, plex, player, opened, monkeypatch):
    monkeypatch.setenv("CRATE_PLEX_TV", plex.address)
    monkeypatch.setenv("CRATE_PLAYERS", str(player))
    monkeypatch.setenv("CRATE_CONVERT", "server")
    monkeypatch.setattr(window, "open_page", opened.append)
    running = []

    def begin():
        crate = factory.build(tmp_path / "home", port=0)
        crate.start()
        running.append(crate)
        return Page(crate)

    yield begin
    for crate in running:
        crate.stop()


@pytest.fixture
def page(start):
    page = start()
    page.sign_in()
    return page

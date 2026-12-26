"""A small web server for one page on one computer.

It listens on 127.0.0.1. Any program or web page on this computer can reach that
address, so each request must also carry the key that only the launcher knows,
and must have been sent to this address by this page.
"""

from __future__ import annotations

import hmac
import json
import logging
import mimetypes
import sys
import threading
import time
from collections.abc import Callable
from http import HTTPStatus
from http.cookies import CookieError, SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import resources
from urllib.parse import parse_qs, urlsplit

from .. import i18n
from ..domain.errors import CrateError, NoRoom, NotSignedIn, PlayerAway, ServerAway
from .routes import Picture, Routes

log = logging.getLogger(__name__)

COOKIE = "crate_key"
LARGEST_REQUEST = 256 * 1024
HEARTBEAT = 15.0  # seconds; also how a closed window is noticed
AT_MOST_EVERY = 0.12  # seconds between two messages to the page
SAFETY = {
    "Content-Security-Policy": (
        "default-src 'none'; script-src 'self'; style-src 'self'; img-src 'self' data:; "
        "font-src 'self'; connect-src 'self'; base-uri 'none'; form-action 'none'; "
        "frame-ancestors 'none'"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "Cross-Origin-Resource-Policy": "same-origin",
}
STATUS = {
    NotSignedIn: HTTPStatus.CONFLICT,
    PlayerAway: HTTPStatus.CONFLICT,
    NoRoom: HTTPStatus.CONFLICT,
    ServerAway: HTTPStatus.SERVICE_UNAVAILABLE,
}
mimetypes.add_type("text/javascript", ".js")
mimetypes.add_type("font/woff2", ".woff2")


class LocalServer(ThreadingHTTPServer):
    daemon_threads = True
    # A second Crate must fail to start here, not share the address.
    allow_reuse_address = False

    def __init__(self, port: int, key: str, routes: Routes) -> None:
        self.key, self.routes = key, routes
        self.files = _files_of_the_page()
        self.pages = 0  # open windows
        self._pages_lock = threading.Lock()
        super().__init__(("127.0.0.1", port), _Handler)

    @property
    def address(self) -> str:
        return f"http://127.0.0.1:{self.server_address[1]}"

    def handle_error(self, request, client_address) -> None:
        """A browser that hangs up is not worth a line. Anything else is."""
        if not isinstance(sys.exception(), ConnectionError):
            log.exception("a request could not be answered")

    def count(self, change: int) -> None:
        with self._pages_lock:
            self.pages += change


def _files_of_the_page() -> dict[str, bytes]:
    """The page as it is now. An update must not change a Crate that is running."""
    found = {}
    waiting = [(name, resources.files("crate") / name) for name in ("static", "messages")]
    while waiting:
        name, place = waiting.pop()
        if place.is_dir():
            waiting += [(f"{name}/{child.name}", child) for child in place.iterdir()]
        else:
            found[name] = place.read_bytes()
    return found


class _Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version, sys_version = "Crate", ""
    server: LocalServer

    def log_message(self, format, *args) -> None:
        """Silence: the first request carries the key in its address."""

    # ---- who is asking

    def do_GET(self) -> None:
        self._answer(self._get)

    def do_POST(self) -> None:
        self._answer(self._post)

    def _answer(self, action: Callable[[str, dict[str, str]], None]) -> None:
        parts = urlsplit(self.path)
        query = {name: values[0] for name, values in parse_qs(parts.query).items()}
        try:
            if not self._is_our_address():
                self._send(HTTPStatus.FORBIDDEN, b"", "text/plain")
            elif parts.path == "/" and self._same(query.get("key")):
                self._let_in()
            elif not self._has_key():
                self._turn_away()
            else:
                action(parts.path, query)
        except CrateError as error:
            status = next((s for kind, s in STATUS.items() if isinstance(error, kind)), 400)
            self._json({"error": error.as_dict()}, status)
        except (ConnectionError, TimeoutError):
            self.close_connection = True  # the window was closed
        except Exception:
            log.exception("%s %s failed", self.command, parts.path)
            self._json({"error": {"key": "error_unexpected", "values": {}}}, 500)

    def _is_our_address(self) -> bool:
        """A name of someone else that points to 127.0.0.1 is not us."""
        port = self.server.server_address[1]
        if self.headers.get("Host") not in {f"127.0.0.1:{port}", f"localhost:{port}"}:
            return False
        origin = self.headers.get("Origin")
        if origin not in {None, f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
            return False
        return self.headers.get("Sec-Fetch-Site") in {None, "same-origin", "none"}

    def _same(self, key: str | None) -> bool:
        return key is not None and hmac.compare_digest(key.encode(), self.server.key.encode())

    def _has_key(self) -> bool:
        try:
            cookie = SimpleCookie(self.headers.get("Cookie", "")).get(COOKIE)
        except CookieError:
            return False
        return cookie is not None and self._same(cookie.value)

    def _let_in(self) -> None:
        """Trade the key in the address for a cookie that scripts cannot read."""
        self.send_response(HTTPStatus.SEE_OTHER)
        self.send_header("Location", "/")
        self.send_header(
            "Set-Cookie", f"{COOKIE}={self.server.key}; Path=/; HttpOnly; SameSite=Strict"
        )
        self._end({"Content-Length": "0", "Cache-Control": "no-store"})

    def _turn_away(self) -> None:
        language = i18n.preferred(self.headers.get("Accept-Language"))
        words = i18n.text(language, "open_from_shortcut")
        page = (
            f'<!doctype html><html lang="{language}"><meta charset="utf-8">'
            f"<title>Crate</title><p>{words}</p></html>"
        )
        self._send(HTTPStatus.FORBIDDEN, page.encode(), "text/html; charset=utf-8")

    # ---- what they ask for

    def _get(self, path: str, query: dict[str, str]) -> None:
        if path == "/":
            self._file("static/index.html")
        elif path.startswith(("/static/", "/messages/")):
            self._file(path[1:])
        elif path == "/api/events":
            self._events()
        else:
            answer = self.server.routes.get(path, query)
            if isinstance(answer, Picture):
                # The address of a cover changes when the cover does.
                self._send(200, answer.data, "image/jpeg", "private, max-age=604800, immutable")
            else:
                self._json(answer)

    def _post(self, path: str, query: dict[str, str]) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        kind = self.headers.get("Content-Type", "").partition(";")[0]
        if length > LARGEST_REQUEST or kind != "application/json":
            self.close_connection = True
            self._send(HTTPStatus.BAD_REQUEST, b"", "text/plain")
            return
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            body = None
        if not isinstance(body, dict):
            self._send(HTTPStatus.BAD_REQUEST, b"", "text/plain")
            return
        self._json(self.server.routes.post(path, body))

    def _file(self, name: str) -> None:
        data = self.server.files.get(name)
        if data is None:
            self._send(HTTPStatus.NOT_FOUND, b"", "text/plain")
            return
        kind = mimetypes.guess_type(name)[0] or "application/octet-stream"
        if kind.startswith("text/") or kind == "application/json":
            kind += "; charset=utf-8"
        cache = "max-age=31536000, immutable" if name.endswith(".woff2") else "no-cache"
        self._send(200, data, kind, cache)

    def _events(self) -> None:
        """Tell the page what changed, until it is closed."""
        news, routes = self.server.routes.news, self.server.routes
        self.close_connection = True
        self.send_response(HTTPStatus.OK)
        self._end(
            {
                "Content-Type": "text/event-stream",
                "Cache-Control": "no-store",
                "Connection": "close",
            }
        )
        self.server.count(+1)
        seen: dict[str, int] = {}
        try:
            while not news.closed:
                changed = news.wait(seen, HEARTBEAT)
                for topic in changed:
                    data = json.dumps(routes.topic(topic), ensure_ascii=False)
                    self.wfile.write(f"event: {topic}\ndata: {data}\n\n".encode())
                if not changed:
                    self.wfile.write(b": still here\n\n")
                self.wfile.flush()
                seen.update(changed)
                time.sleep(AT_MOST_EVERY)
        finally:
            self.server.count(-1)

    # ---- answering

    def _json(self, value: object, status: int = 200) -> None:
        body = json.dumps(value, ensure_ascii=False).encode()
        self._send(status, body, "application/json; charset=utf-8")

    def _send(self, status: int, body: bytes, kind: str, cache: str = "no-store") -> None:
        self.send_response(status)
        self._end({"Content-Type": kind, "Content-Length": str(len(body)), "Cache-Control": cache})
        self.wfile.write(body)

    def _end(self, headers: dict[str, str]) -> None:
        for name, value in (headers | SAFETY).items():
            self.send_header(name, value)
        self.end_headers()

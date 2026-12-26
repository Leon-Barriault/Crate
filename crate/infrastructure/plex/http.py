"""A small HTTP client that keeps its connections open.

A page of album covers is dozens of requests. Opening a secure connection for
each of them would be slower than the pictures themselves.
"""

from __future__ import annotations

import http.client
import ssl
import threading
from collections import defaultdict
from collections.abc import Mapping
from urllib.parse import urlsplit

Origin = tuple[str, str, int]
IDLE = 6  # connections kept per server


class Reply:
    """An answer that is read in pieces. Use it in a with block."""

    def __init__(
        self,
        client: Client,
        origin: Origin,
        connection: http.client.HTTPConnection,
        response: http.client.HTTPResponse,
    ) -> None:
        self._client, self._origin = client, origin
        self._connection, self._response = connection, response
        self.status = response.status
        self.headers = response.headers

    def read(self, size: int | None = None) -> bytes:
        return self._response.read() if size is None else self._response.read(size)

    def __enter__(self) -> Reply:
        return self

    def __exit__(self, *_) -> None:
        # A connection can be used again only when its answer was read to the end.
        if self._response.isclosed() and not self._response.will_close:
            self._client.keep(self._origin, self._connection)
        else:
            self._connection.close()


class Client:
    def __init__(self) -> None:
        self._secure = ssl.create_default_context()
        self._idle: dict[Origin, list[http.client.HTTPConnection]] = defaultdict(list)
        self._lock = threading.Lock()

    def request(
        self, method: str, url: str, headers: Mapping[str, str], timeout: float = 20
    ) -> Reply:
        """Raises OSError or HTTPException when there is no answer."""
        parts = urlsplit(url)
        if parts.scheme not in {"http", "https"} or not parts.hostname:
            raise ValueError("not a web address")
        port = parts.port or (443 if parts.scheme == "https" else 80)
        origin = (parts.scheme, parts.hostname, port)
        target = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")

        connection = self._take(origin)
        if connection is not None:
            try:
                return self._send(connection, origin, method, target, headers, timeout)
            except (OSError, http.client.HTTPException):
                # The server hung up on an idle connection. That says nothing
                # about the server, so ask once more on a fresh one.
                connection.close()
        connection = self._open(origin, timeout)
        try:
            return self._send(connection, origin, method, target, headers, timeout)
        except BaseException:
            connection.close()
            raise

    def _send(self, connection, origin, method, target, headers, timeout) -> Reply:
        if connection.sock is not None:
            connection.sock.settimeout(timeout)
        connection.request(method, target, headers=dict(headers))
        return Reply(self, origin, connection, connection.getresponse())

    def _open(self, origin: Origin, timeout: float) -> http.client.HTTPConnection:
        scheme, host, port = origin
        if scheme == "https":
            return http.client.HTTPSConnection(host, port, timeout=timeout, context=self._secure)
        return http.client.HTTPConnection(host, port, timeout=timeout)

    def _take(self, origin: Origin) -> http.client.HTTPConnection | None:
        with self._lock:
            return self._idle[origin].pop() if self._idle[origin] else None

    def keep(self, origin: Origin, connection: http.client.HTTPConnection) -> None:
        with self._lock:
            if len(self._idle[origin]) < IDLE:
                self._idle[origin].append(connection)
                return
        connection.close()

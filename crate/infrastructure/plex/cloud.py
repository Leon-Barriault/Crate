"""plex.tv: signing in, and finding the servers of an account."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode

from ...domain.errors import CrateError, NotSignedIn, ServerAway
from ...ports import ServerCard, Ticket
from .identity import Identity

log = logging.getLogger(__name__)

PLEX_TV = "https://plex.tv"
SIGN_IN_PAGE = "https://app.plex.tv/auth"


class PlexCloud:
    """Uses the system's proxy and certificates, unlike the server at home."""

    def __init__(self, identity: Identity, address: str = PLEX_TV) -> None:
        self._identity, self._address = identity, address

    def begin(self) -> Ticket:
        pin = self._ask("POST", "/api/v2/pins", {"strong": "true"})
        query = urlencode(
            {
                "clientID": self._identity.client,
                "code": pin["code"],
                "context[device][product]": "Crate",
            },
            quote_via=quote,
        )
        return Ticket(str(pin["id"]), str(pin["code"]), f"{SIGN_IN_PAGE}#?{query}")

    def accepted(self, ticket: Ticket) -> str | None:
        try:
            pin = self._ask("GET", f"/api/v2/pins/{ticket.id}")
        except _Refused as refused:
            if refused.status == 404:
                raise CrateError("error_sign_in_expired") from None
            raise ServerAway("plex.tv") from None
        return pin.get("authToken") or None

    def person(self, token: str) -> str:
        user = self._ask("GET", "/api/v2/user", token=token)
        return str(user.get("friendlyName") or user.get("title") or user.get("username") or "")

    def servers(self, token: str) -> list[ServerCard]:
        query = {"includeHttps": "1", "includeRelay": "1", "includeIPv6": "1"}
        found = self._ask("GET", "/api/v2/resources", query, token)
        cards = [
            ServerCard(
                id=str(item["clientIdentifier"]),
                name=str(item.get("name") or "Plex"),
                token=str(item.get("accessToken") or token),
                addresses=_addresses(item),
            )
            for item in found
            if "server" in str(item.get("provides", "")).split(",")
        ]
        owned = {str(item.get("clientIdentifier")) for item in found if item.get("owned")}
        return sorted(cards, key=lambda card: card.id not in owned)

    def leave(self, token: str) -> None:
        self._ask("DELETE", "/api/v2/users/signout", token=token)

    def _ask(self, method: str, path: str, query: dict | None = None, token: str | None = None):
        url = f"{self._address}{path}" + (f"?{urlencode(query)}" if query else "")
        request = urllib.request.Request(  # noqa: S310 - the address is ours
            url, method=method, headers=self._identity.headers(token)
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as reply:  # noqa: S310
                body = reply.read()
        except urllib.error.HTTPError as error:
            log.info("plex.tv said %s to %s %s", error.code, method, path)
            if error.code == 401 and token:
                raise NotSignedIn from None
            raise _Refused(error.code) from None
        except OSError as error:
            log.info("plex.tv does not answer: %s", type(error).__name__)
            raise ServerAway("plex.tv") from None
        try:
            return json.loads(body) if body else {}
        except ValueError:
            raise ServerAway("plex.tv") from None


class _Refused(ServerAway):
    """plex.tv answered, but not with what was asked for."""

    def __init__(self, status: int) -> None:
        super().__init__("plex.tv")
        self.status = status


def _addresses(item: dict) -> tuple[str, ...]:
    """Where a server may be, best first: at home, over the internet, relayed."""
    at_home = item.get("owned") or item.get("home") or item.get("publicAddressMatches")
    ranked: list[tuple[int, str]] = []
    for connection in item.get("connections") or []:
        uri = str(connection.get("uri") or "")
        if not uri.startswith(("http://", "https://")):
            continue
        local, relay = bool(connection.get("local")), bool(connection.get("relay"))
        if local and not at_home:
            continue  # an address in someone else's house
        rank = 40 if relay else 0 if local else 20
        rank += 1 if connection.get("IPv6") else 0
        ranked.append((rank + (0 if uri.startswith("https") else 10), uri))
        # Some routers refuse the secure name of a server at home. The plain
        # address on the same network is the next best thing.
        address, port = connection.get("address"), connection.get("port")
        if local and uri.startswith("https") and address and not item.get("httpsRequired"):
            host = f"[{address}]" if ":" in str(address) else address
            ranked.append((rank + 10, f"http://{host}:{port}"))
    return tuple(dict.fromkeys(uri for _, uri in sorted(ranked, key=lambda pair: pair[0])))

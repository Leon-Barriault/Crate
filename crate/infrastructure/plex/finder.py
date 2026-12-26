"""Finding the address at which a server answers."""

from __future__ import annotations

import http.client
import json
import logging
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait

from ...domain.errors import ServerAway
from ...ports import ServerCard
from .http import Client
from .identity import Identity
from .server import PlexServer

log = logging.getLogger(__name__)

PATIENCE = 6.0  # seconds for the whole search
GRACE = 0.6  # seconds a better address gets once another one answered


class PlexFinder:
    """Tries every address at once and takes the best one that answers."""

    def __init__(self, client: Client, identity: Identity) -> None:
        self._client, self._identity = client, identity

    def reach(self, card: ServerCard) -> PlexServer:
        address = self._best(card)
        if address is None:
            log.info("%s does not answer at any of %d addresses", card.name, len(card.addresses))
            raise ServerAway(card.name)
        return PlexServer(self._client, self._identity, card, address)

    def _best(self, card: ServerCard) -> str | None:
        if not card.addresses:
            return None
        pool = ThreadPoolExecutor(len(card.addresses), thread_name_prefix="find")
        tries = [pool.submit(self._is_it, address, card.id) for address in card.addresses]
        try:
            until = time.monotonic() + PATIENCE
            graced = False
            while True:
                answered = [i for i, t in enumerate(tries) if t.done() and t.result()]
                waiting = [t for t in tries[: answered[0] if answered else None] if not t.done()]
                left = until - time.monotonic()
                if not waiting or left <= 0:
                    return card.addresses[answered[0]] if answered else None
                if answered and not graced:
                    graced, until = True, min(until, time.monotonic() + GRACE)
                    left = until - time.monotonic()
                wait(waiting, timeout=max(left, 0), return_when=FIRST_COMPLETED)
        finally:
            pool.shutdown(wait=False, cancel_futures=True)

    def _is_it(self, address: str, wanted: str) -> bool:
        """Whether the expected server is there. Asked without the token.

        Another device may have this address today. The token goes only to a
        server that has said who it is.
        """
        try:
            with self._client.request(
                "GET", f"{address}/identity", self._identity.headers(), PATIENCE
            ) as reply:
                body = json.loads(reply.read())
            return body["MediaContainer"]["machineIdentifier"] == wanted
        except (OSError, http.client.HTTPException, ValueError, KeyError, TypeError):
            return False

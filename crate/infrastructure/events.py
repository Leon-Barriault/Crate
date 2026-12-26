"""Tells every open page what changed, without telling it twice."""

from __future__ import annotations

import threading

TOPICS = ("status", "library", "player", "shelf", "jobs")


class Bulletin:
    """Counts changes per topic. A page asks what is new since it last looked."""

    def __init__(self) -> None:
        self._changed = threading.Condition()
        self._counts = dict.fromkeys(TOPICS, 1)
        self._closed = False

    def tell(self, *topics: str) -> None:
        with self._changed:
            for topic in topics:
                self._counts[topic] += 1
            self._changed.notify_all()

    def wait(self, seen: dict[str, int], seconds: float) -> dict[str, int]:
        """What changed since `seen`, or nothing after that many seconds."""
        with self._changed:
            self._changed.wait_for(lambda: self._closed or self._counts != seen, seconds)
            return {t: n for t, n in self._counts.items() if seen.get(t) != n}

    @property
    def closed(self) -> bool:
        return self._closed

    def close(self) -> None:
        with self._changed:
            self._closed = True
            self._changed.notify_all()

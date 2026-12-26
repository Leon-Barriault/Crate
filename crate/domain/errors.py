"""What can go wrong, as keys. The page turns a key into a sentence."""

from __future__ import annotations


class CrateError(Exception):
    """Something the person can act on.

    Carries a message key and values, never a sentence, so that the words follow
    the language of the page and not the language of the moment it happened.
    """

    def __init__(self, key: str, **values: str | int | float) -> None:
        super().__init__(key)
        self.key = key
        self.values = values

    def as_dict(self) -> dict:
        return {"key": self.key, "values": self.values}


class NotSignedIn(CrateError):
    """Plex does not know us, or no longer does."""

    def __init__(self) -> None:
        super().__init__("error_not_signed_in")


class ServerAway(CrateError):
    """The Plex server does not answer."""

    def __init__(self, name: str = "Plex") -> None:
        super().__init__("error_server_away", name=name)


class PlayerAway(CrateError):
    """The player is not plugged in, or was unplugged just now."""

    def __init__(self) -> None:
        super().__init__("error_player_away")


class NoRoom(CrateError):
    """The songs do not fit."""

    def __init__(self, missing: int) -> None:
        super().__init__("error_no_room", bytes=missing)
        self.missing = missing


class Stopped(Exception):
    """The person pressed Cancel. Not an error: they asked for it."""

"""How Crate introduces itself to Plex."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Identity:
    client: str  # a random number, made once for this computer
    version: str
    device: str  # shown in the list of devices of the Plex account
    platform: str = "Windows"

    def headers(self, token: str | None = None) -> dict[str, str]:
        values = {
            "Accept": "application/json",
            "X-Plex-Client-Identifier": self.client,
            "X-Plex-Product": "Crate",
            "X-Plex-Version": self.version,
            "X-Plex-Platform": self.platform,
            "X-Plex-Device": self.platform,
            "X-Plex-Device-Name": self.device.encode("ascii", "replace").decode("ascii"),
        }
        # The token goes in a header and nowhere else. Addresses end up in logs.
        if token:
            values["X-Plex-Token"] = token
        return values

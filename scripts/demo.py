#!/usr/bin/env python3
"""Try Crate with invented albums, and with a folder in place of the player.

Nothing on this computer is touched, except a temporary folder.
"""

from __future__ import annotations

import os
import random
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from crate.__main__ import main  # noqa: E402
from crate.infrastructure import window  # noqa: E402
from tests.simulated_plex import Plex  # noqa: E402


def demo() -> int:
    lengths: dict[tuple[str, int], int] = {}
    minutes = random.Random(3)  # noqa: S311 - the length of a song is no secret
    with tempfile.TemporaryDirectory(prefix="crate-demo-") as folder:
        player = Path(folder, "player")
        (player / "Music").mkdir(parents=True)
        plex = Plex(
            seconds=lambda key, n: lengths.setdefault((key, n), minutes.randint(120, 330)),
            accept_after=2,
            bytes_per_second=250_000,
        )
        os.environ.update(
            CRATE_HOME=str(Path(folder, "home")),
            CRATE_PLAYERS=str(player),
            CRATE_PLEX_TV=plex.address,
        )
        window.open_page = lambda address: None  # the demo says yes by itself
        print(f"The player is this folder: {player}")
        print("Close the window to end the demo.")
        try:
            return main()
        finally:
            plex.close()


if __name__ == "__main__":
    raise SystemExit(demo())

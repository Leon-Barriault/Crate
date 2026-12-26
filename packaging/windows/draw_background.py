#!/usr/bin/env python3
"""Draw the background of the installer: the player of Crate's own first page.

    python packaging/windows/draw_background.py

Run it again when the drawing of the player changes. It needs the tools of
`make install-app-checks`. The texts are not part of the picture: the installer
writes them in the language of the person.
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import sync_playwright  # noqa: E402

from crate import factory  # noqa: E402

# The size of the window of the installer, and how much larger to draw it: for a
# normal screen, and for one with twice as many pixels.
WIDTH, HEIGHT = 596, 432
PICTURES = {"background.png": 1, "background-large.png": 1272 / WIDTH}
ALONE = """() => {
  const player = document.querySelector(".device");
  document.body.replaceChildren(player);
  Object.assign(player.style, { position: "absolute", right: "38px", top: "0" });
  player.querySelector(".cable").style.height = "52px";
}"""


def main() -> int:
    os.environ["CRATE_PLAYERS"] = ""
    with tempfile.TemporaryDirectory() as folder, sync_playwright() as playwright:
        crate = factory.build(Path(folder), port=0)
        crate.start()
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROME"))
        for name, scale in PICTURES.items():
            page = browser.new_page(
                viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=scale
            )
            page.goto(crate.address)
            page.locator(".device").wait_for(state="attached")
            page.set_viewport_size({"width": WIDTH, "height": HEIGHT})
            page.evaluate(ALONE)
            page.wait_for_timeout(400)
            page.screenshot(path=Path(__file__).with_name(name))
            page.close()
        browser.close()
        crate.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

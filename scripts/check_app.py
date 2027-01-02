#!/usr/bin/env python3
"""Drive the real page in a real browser, against a simulated Plex and player.

Each check is one sentence that must be true for the person in front of the
screen. Pictures go to artifacts/, so that a failure can be looked at.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from playwright.sync_api import Browser, BrowserContext, Error, Page, sync_playwright  # noqa: E402

from crate import factory  # noqa: E402
from crate.infrastructure import window  # noqa: E402
from tests.music import RECORDS, Record  # noqa: E402
from tests.simulated_plex import Plex  # noqa: E402

PICTURES = ROOT / "artifacts"
MESSAGES = {
    n: json.loads((ROOT / f"crate/messages/{n}.json").read_text("utf-8")) for n in ["en", "fr"]
}
LEFT_IN_ENGLISH = {"Albums", "Crate {n}", "{n} album", "{n} albums", "{n} min"}


class World:
    """A Crate with everything around it, and a browser looking at it."""

    def __init__(self, browser: Browser, records=RECORDS, language="en-CA", width=1240, **options):
        self.folder = Path(tempfile.mkdtemp(prefix="crate-check-"))
        self.player = self.folder / "player"
        (self.player / "Music").mkdir(parents=True)
        self.plex = Plex(records=records)
        os.environ.update(
            CRATE_PLEX_TV=self.plex.address,
            CRATE_PLAYERS=str(self.player),
            CRATE_CONVERT="server",
        )
        self.crate = factory.build(self.folder / "home", port=0)
        self.crate.start()
        size = {"width": width, "height": 800}
        self.context: BrowserContext = browser.new_context(
            viewport=size, locale=language, **options
        )
        self.page: Page = self.context.new_page()
        self.trouble: list[str] = []
        self.page.on("pageerror", lambda error: self.trouble.append(f"page error: {error}"))
        self.page.on("console", self._listen)
        self.page.on("request", self._watch)
        self.page.goto(self.crate.address)

    def _listen(self, message) -> None:
        if message.type in {"error", "warning"}:
            self.trouble.append(f"{message.type}: {message.text}")

    def _watch(self, request) -> None:
        if not request.url.startswith((self.crate.server.address, "data:", "blob:")):
            self.trouble.append(f"asked someone else: {request.url}")

    def sign_in(self) -> World:
        self.page.locator(".white").click()
        self.page.locator(".card").first.wait_for()
        return self

    def until(self, question: Callable[[], object], seconds: float = 10) -> None:
        end = time.monotonic() + seconds
        while not question():
            if time.monotonic() > end:
                raise AssertionError("this did not happen in time")
            self.page.wait_for_timeout(25)

    def look(self) -> None:
        """What the app does every second or two."""
        self.crate.player.look()

    def go(self, address: str) -> None:
        self.page.evaluate("address => (location.hash = address)", address)
        self.page.wait_for_timeout(250)

    def picture(self, name: str) -> None:
        PICTURES.mkdir(exist_ok=True)
        self.page.wait_for_timeout(700)  # until the colours have settled
        self.page.screenshot(path=PICTURES / f"{name}.jpg", type="jpeg", quality=85)

    def close(self) -> None:
        self.context.close()
        self.crate.stop()
        self.plex.close()


def check(condition: object, otherwise: str) -> None:
    if not condition:
        raise AssertionError(otherwise)


# ---- the checks


def one_press_puts_an_album_on_the_player(browser: Browser) -> None:
    world = World(browser)
    world.picture("first-visit")
    page = world.sign_in().page
    world.plex.bytes_per_second = 150_000
    world.go("#/album/110")
    page.locator(".act[data-state=ready]").click()
    page.locator(".screen[data-show=busy] img").wait_for()
    check(page.locator(".act[data-state=copying]").count(), "the button does not say it is copying")
    world.picture("copying")
    world.plex.bytes_per_second = 0
    page.locator(".act[data-state=there]").wait_for()
    check(page.locator(".mark[data-state=there]").count() == 9, "not every song has its mark")
    songs = sorted(p.name for p in (world.player / "Music").rglob("*.flac"))
    check(songs[1] == "02 L’heure bleue.flac" and len(songs) == 9, f"wrong files: {songs}")
    page.go_back()
    marked = page.locator('.card[data-state="there"]')
    marked.wait_for()
    check(marked.count() == 1, "the album is not marked in the library")
    world.until(lambda: page.locator(".screen[data-show=idle]").count(), 10)
    world.picture("library")
    check(world.trouble == [], str(world.trouble))
    world.close()


def an_album_can_be_dragged_and_removed(browser: Browser) -> None:
    world = World(browser).sign_in()
    page = world.page
    page.locator(".card").nth(1).drag_to(page.locator(".side"))
    row = page.locator(".side .row", has_text="Grande marée")
    row.locator("em").wait_for()
    row.hover()
    row.locator(".icon-button").click()
    row.locator(".sure").click()
    world.until(lambda: not row.count())
    check(not list((world.player / "Music").rglob("*.flac")), "songs are still there")
    check(world.trouble == [], str(world.trouble))
    world.close()


def everything_on_the_player_can_be_seen_and_removed(browser: Browser) -> None:
    world = World(browser)
    music = world.player / "Music"
    (music / "Old Tapes").mkdir()
    for side in "AB":
        (music / "Old Tapes" / f"Side {side}.mp3").write_bytes(b"1" * 3_000_000)
    page = world.sign_in().page
    for album in ("110", "120"):
        world.crate.queue.add(album)
    world.until(lambda: page.locator(".side .row em").count() == 2)
    page.locator(".side .inside").click()
    albums = page.locator(".contents .scroll > div > .held")
    world.until(lambda: albums.count() == 2)
    others = page.locator(".part .held")
    check(others.locator(".what b").inner_text() == "Old Tapes", "songs of others are not shown")

    # What Crate did not copy is gone for good, and the button says so.
    others.locator(".held-row .icon-button").click()
    sure = others.locator(".held-row .sure")
    check(sure.inner_text() == "Delete 2 songs for good", f"the button says {sure.inner_text()}")
    others.locator(".held-row .held-question .text").last.click()  # Keep
    check(len(list(music.rglob("Side*"))) == 2, "Keep did not keep")
    others.locator(".held-open").click()
    side = others.locator(".held-song", has_text="Side A")
    side.locator(".icon-button").click()
    check(side.locator(".sure").inner_text() == "Delete for good", "one song sounds like many")
    world.picture("delete-for-good")
    side.locator(".sure").click()
    world.until(lambda: not side.count())
    check([p.name for p in music.rglob("Side*")] == ["Side B.mp3"], "the wrong song is gone")

    tide = page.locator(".held", has_text="Grande marée").first
    tide.locator(".held-open").click()
    song = tide.locator(".held-song", has_text="Cap au nord")
    song.locator(".icon-button").click()
    page.locator(".held-open").last.focus()  # looking elsewhere is not a yes
    check(song.locator("em").is_visible(), "the question stays although nobody answers")
    song.locator(".icon-button").click()
    world.picture("everything-on-the-player")
    song.locator(".sure").click()
    world.until(lambda: not song.count())
    left = sorted(p.name for p in (music / "Les Goélands").rglob("*.flac"))
    check(len(left) == 8 and "03 Cap au nord.flac" not in left, f"the wrong songs are left: {left}")
    check(tide.locator(".held-count").inner_text() == "8 songs", "the number of songs is old")

    # The keyboard goes on with the next song.
    world.until(lambda: page.evaluate("document.activeElement.ariaLabel") == "Remove: Sel")
    page.keyboard.press("Enter")
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Enter")
    world.until(lambda: tide.locator(".held-song").count() == 7)

    # The same, on the page of the album.
    tide.locator(".held-songs + .text").click()
    row = page.locator(".song", has_text="Marnage")
    row.hover()
    row.locator(".held-tools .icon-button").click()
    row.locator(".sure").click()
    row.locator('.mark[data-state=""]').wait_for(state="attached")
    check(page.locator(".act b").inner_text() == "Copy the other 3 songs", "the button is wrong")

    page.locator(".side .row", has_text="Grande marée").locator("a").click()
    songs = page.locator(".held-song", has_text="Sel")
    page.locator('.held-open[aria-expanded="true"]').wait_for()
    check(not songs.count(), "a removed song came back")
    tide.locator(".held-row .icon-button").click()
    tide.locator(".held-row .sure").click()
    world.until(lambda: albums.count() == 1)
    check((music / "Old Tapes" / "Side B.mp3").exists(), "a song of others is gone")
    check(not (music / "Les Goélands").exists(), "an empty folder is left")

    # Songs that are copied or deleted in the Explorer meanwhile.
    (music / "Side C.mp3").write_bytes(b"1" * 2_000_000)
    world.go("#/")
    world.go("#/player")
    page.locator(".held-song", has_text="Side C").wait_for()
    world.player.rename(world.player.with_name("away"))
    world.look()
    page.locator(".empty", has_text="Plug in your MP3 player").wait_for()
    check(world.trouble == [], str(world.trouble))
    world.close()


def the_keyboard_is_enough(browser: Browser) -> None:
    world = World(browser)
    page = world.page
    page.locator(".white").focus()
    page.keyboard.press("Enter")
    page.locator(".card").first.wait_for()
    page.keyboard.press("/")
    page.keyboard.type("grande maree")  # without the accent
    world.until(lambda: page.locator(".card").count() == 1)
    page.keyboard.press("Tab")
    for _ in range(12):
        if page.evaluate("document.activeElement.matches('.card .open')"):
            break
        page.keyboard.press("Tab")
    page.keyboard.press("Enter")
    page.locator(".hero").wait_for()
    check(page.evaluate("document.activeElement.tagName") == "H1", "the title is not announced")
    for _ in range(5):
        page.keyboard.press("Tab")
        if page.evaluate("document.activeElement.matches('.act')"):
            break
    page.keyboard.press("Enter")
    page.locator(".act[data-state=there]").wait_for()
    page.keyboard.press("Escape")
    world.until(lambda: "search" in page.url)
    check(page.locator(".card").count() == 1, "the search was forgotten")
    world.close()


def french_leaves_no_english_behind(browser: Browser) -> None:
    """Every page, with every text that differs between the two languages."""
    english = {
        text
        for key, text in MESSAGES["en"].items()
        if text != MESSAGES["fr"][key] and "{" not in text and text not in LEFT_IN_ENGLISH
    }
    world = World(browser, language="fr-CA")
    world.plex.libraries = (("3", "Discothèque"),)  # this name comes from Plex
    page = world.page

    def leftovers(where: str) -> None:
        said = page.evaluate(
            """() => {
              const texts = [];
              const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
              while (walk.nextNode()) texts.push(walk.currentNode.data.trim());
              for (const e of document.querySelectorAll("[title],[aria-label],[placeholder]"))
                texts.push(e.title, e.ariaLabel, e.placeholder);
              return texts.filter(Boolean);
            }"""
        )
        left = sorted(english & set(said))
        check(not left, f"English on {where}: {left}")

    page.locator(".white").wait_for()
    leftovers("the first page")
    check(page.evaluate("document.documentElement.lang") == "fr-CA", "the language is not named")
    world.sign_in()
    leftovers("the library")
    for address in (
        "#/artists",
        "#/artist/artist-halden-radio",
        "#/album/210",
        "#/playlists",
        "#/playlist/900",
        "#/search/moon",
    ):
        world.go(address)
        leftovers(address)
    (world.player / "Music" / "Côté A.mp3").write_bytes(b"1")
    world.crate.queue.add("110")
    world.until(lambda: not world.crate.queue.is_busy())
    world.go("#/player")
    page.locator(".held-open").click()
    page.locator(".held-song .icon-button").first.click()
    leftovers("everything on the player")
    page.locator(".part .icon-button").first.click()
    leftovers("the question before a song is deleted for good")
    page.locator('.icon-button[title="Réglages"]').click()
    leftovers("the settings")
    world.picture("settings-fr")
    page.keyboard.press("Escape")
    world.player.rename(world.player.with_name("away"))
    world.look()
    page.locator(".alone:visible").wait_for()
    leftovers("the page without a player")
    world.picture("unplugged-fr")
    page.locator(".language").click()
    page.locator('.language[lang="fr"]').wait_for()
    check(page.locator(".alone b").inner_text() == MESSAGES["en"]["plug_in"], "no English after EN")
    world.until(lambda: world.crate.server.routes.topic("status")["language"] == "en")
    check(world.trouble == [], str(world.trouble))
    world.close()


def a_small_window_shows_everything(browser: Browser) -> None:
    for language in ("en-CA", "fr-CA"):
        world = World(browser, language=language, width=360)
        page = world.page

        def fits(where: str, page: Page = page) -> None:
            wide = page.evaluate(
                """() => [...document.querySelectorAll("body *")]
                  .filter((e) => e.checkVisibility() && !e.closest(".device, #said"))
                  .filter((e) => e.getBoundingClientRect().right > innerWidth + 1)
                  .map((e) => e.className || e.tagName).slice(0, 5)"""
            )
            check(not wide, f"{where} is too wide at 360 pixels: {wide}")

        page.locator(".white").wait_for()
        fits("the first page")
        world.sign_in()
        for address in (
            "#/",
            "#/artists",
            "#/playlists",
            "#/artist/artist-halden-radio",
            "#/album/170",
            "#/playlist/900",
        ):
            world.go(address)
            fits(address)
        world.go("#/album/170")
        page.locator(".act").click()
        page.locator(".act[data-state=there]").wait_for()
        fits("an album on the player")
        (world.player / "Music" / f"{'Long name ' * 9}.mp3").write_bytes(b"1")
        world.go("#/player")
        page.locator(".held-open").first.click()
        page.locator(".held-song .icon-button").first.click()
        page.locator(".held-song", has_text="Long name").wait_for()
        fits("everything on the player")
        page.locator(".held-song", has_text="Long name").locator(".icon-button").click()
        fits("the question before a song is deleted for good")
        world.picture(f"small-player-{language[:2]}")
        world.go("#/album/170")
        page.locator(".act[data-state=there]").wait_for()
        world.picture(f"small-{language[:2]}")
        page.locator(".dock").click()
        page.locator(".sheet:visible").wait_for()
        fits("the player")
        world.close()


def text_on_a_bright_cover_can_be_read(browser: Browser) -> None:
    """At least 4.5 to 1, also when all four corners are white."""
    colors = ("ffffff", "fff200", "ffffff", "00ffea")
    bright = Record(**{**vars(RECORDS[0]), "colors": colors})
    world = World(browser, records=(bright,)).sign_in()
    world.go("#/album/100")
    world.page.locator("#wash i.on").wait_for(state="attached")
    corners = world.page.evaluate(
        """() => ["--tl", "--tr", "--bl", "--br"].map((name) => {
          const { style } = document.querySelector("#wash i.on");
          return style.getPropertyValue(name).match(/[0-9]+/g).map(Number);
        })"""
    )

    def luminance(rgb: list[float]) -> float:
        parts = [c / 255 for c in rgb]
        parts = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in parts]
        return 0.2126 * parts[0] + 0.7152 * parts[1] + 0.0722 * parts[2]

    for ground in corners:
        soft = [0.74 * 255 + 0.26 * c for c in ground]  # the quieter text
        contrast = (luminance(soft) + 0.05) / (luminance(ground) + 0.05)
        check(contrast >= 4.5, f"contrast {contrast:.1f} on {ground}")
    world.close()


def a_name_is_never_code(browser: Browser) -> None:
    nasty = '<img src=x onerror="document.title=1">'
    record = Record(**{**vars(RECORDS[0]), "title": nasty, "artist": nasty, "songs": (nasty,)})
    world = World(browser, records=(record,)).sign_in()
    page = world.page
    check(page.locator(".card b").inner_text() == nasty, "the name is not shown as it is")
    world.go("#/album/100")
    page.locator(".act").click()
    page.locator(".act[data-state=there]").wait_for()
    if os.name != "nt":  # Windows has no such file names
        (world.player / "Music" / f"{nasty}.mp3").write_bytes(b"1")
    world.go("#/player")
    page.locator(".held-open").first.click()
    page.locator(".held-song").first.wait_for()
    world.page.wait_for_timeout(300)
    check(page.title() == "Crate", "a name ran as code")
    check(not page.locator('img[src="x"]').count(), "a name became part of the page")
    world.close()


def five_thousand_albums_are_no_burden(browser: Browser) -> None:
    base = vars(RECORDS[0])
    many = tuple(
        Record(**{**base, "key": f"{n}", "title": f"Album {n}", "artist": f"Artist {n % 700}"})
        for n in range(10_000, 15_000)
    )
    world = World(browser, records=many)
    page = world.page
    page.locator(".white").click()
    page.locator(".card").first.wait_for()
    began = time.monotonic()
    page.locator(".sort select").select_option("title")
    page.locator(".card b", has_text="Album 10000").wait_for()
    check(time.monotonic() - began < 2, "sorting takes longer than 2 seconds")
    check(page.locator(".card").count() < 400, "the page draws albums nobody sees")
    page.locator(".scroll").evaluate("e => e.scrollTo(0, 6000)")
    world.until(lambda: page.locator(".card").count() > 60)
    page.locator(".search input").fill("Album 14999")
    page.locator(".card b", has_text="Album 14999").wait_for()
    world.close()


def one_press_puts_a_playlist_on_the_player(browser: Browser) -> None:
    world = World(browser).sign_in()
    page = world.page
    world.go("#/playlists")
    page.locator(".card b", has_text="Road trip").wait_for()
    world.go("#/playlist/900")
    page.locator(".act[data-state=ready]").click()
    page.locator(".act[data-state=there]").wait_for()
    songs = sorted(p.name for p in (world.player / "Music" / "Playlists" / "Road trip").iterdir())
    check("Playlist.m3u8" in songs and len(songs) == 5, f"wrong playlist files: {songs}")
    check(songs[0].startswith("01 "), f"playlist is not in order: {songs}")
    world.go("#/player")
    page.locator(".held", has_text="Road trip").wait_for()
    check(world.trouble == [], str(world.trouble))
    world.close()


def with_reduced_motion_nothing_moves(browser: Browser) -> None:
    world = World(browser, reduced_motion="reduce").sign_in()
    page = world.page
    page.evaluate(
        """() => {
          window.moved = 0;
          const count = (node) => node.classList?.contains("ghost") && window.moved++;
          new MutationObserver((changes) => changes.forEach((c) => c.addedNodes.forEach(count)))
            .observe(document.body, { childList: true });
        }"""
    )
    page.locator(".card").first.hover()
    page.locator(".card .go").first.click()
    page.locator('.card[data-state="there"]').wait_for()
    check(page.evaluate("window.moved") == 0, "the cover still flies")
    running = page.evaluate(
        "document.getAnimations().filter((a) => a.playState === 'running').length"
    )
    check(running == 0, "something still moves")
    world.close()


CHECKS = [
    one_press_puts_an_album_on_the_player,
    one_press_puts_a_playlist_on_the_player,
    an_album_can_be_dragged_and_removed,
    everything_on_the_player_can_be_seen_and_removed,
    the_keyboard_is_enough,
    french_leaves_no_english_behind,
    a_small_window_shows_everything,
    text_on_a_bright_cover_can_be_read,
    a_name_is_never_code,
    five_thousand_albums_are_no_burden,
    with_reduced_motion_nothing_moves,
]


def main() -> int:
    window.open_page = lambda address: None  # the simulated person says yes by itself
    wanted = sys.argv[1:]
    failed = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=os.environ.get("CHROME"))
        for run in CHECKS:
            if wanted and run.__name__ not in wanted:
                continue
            sentence = run.__name__.replace("_", " ")
            try:
                run(browser)
            except (AssertionError, Error) as error:
                failed += 1
                print(f"FAIL {sentence}\n     {str(error)[:900]}")
            else:
                print(f"ok   {sentence}")
        browser.close()
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

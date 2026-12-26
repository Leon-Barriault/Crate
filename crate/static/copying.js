// Asking for a copy, from anywhere on the page.

import { attempt, onPlayer, say, state } from "./state.js";
import { t } from "./words.js";

const calm = matchMedia("(prefers-reduced-motion: reduce)");

/** Put an album, or some songs of it, on the player. */
export async function copy(key, songs, from) {
  if (!state.player.current) {
    say(t("error_player_away"));
    document.querySelector(".side")?.classList.add("open");
    return;
  }
  const answer = await attempt("copy", songs ? { album: key, songs } : { album: key });
  if (answer && from) fly(from);
}

/** The cover travels to the display of the player: that is where it went. */
function fly(from) {
  const screen = document.querySelector(".side .screen, .side .mini");
  if (calm.matches || !screen || !from.isConnected) return;
  const to = [...document.querySelectorAll(".side .mini, .side .screen")]
    .map((element) => element.getBoundingClientRect())
    .find((box) => box.width > 0);
  const start = from.getBoundingClientRect();
  if (!to || !start.width) return;
  const ghost = from.cloneNode(true);
  ghost.className = "cover ghost";
  Object.assign(ghost.style, {
    left: `${start.left}px`,
    top: `${start.top}px`,
    width: `${start.width}px`,
    height: `${start.height}px`,
  });
  document.body.append(ghost);
  const scale = to.width / start.width;
  const move = `translate(${to.left - start.left}px, ${to.top - start.top}px) scale(${scale})`;
  ghost
    .animate([{ transform: "none" }, { transform: move, opacity: 1, offset: 0.92 }, { transform: move, opacity: 0 }], {
      duration: 460,
      easing: "cubic-bezier(.3,.75,.25,1)",
    })
    .finished.finally(() => ghost.remove());
}

/** How much of an album is on the player, in the format that is wanted now. */
export function progressOf(page) {
  const there = onPlayer(page.key)?.songs ?? {};
  const wanted = state.status.format;
  const missing = page.songs.filter((song) => there[song.key] !== wanted);
  const sizes = page.sizes[wanted] ?? {};
  return {
    missing,
    there: page.songs.length - missing.length,
    any: page.songs.some((song) => song.key in there),
    bytes: missing.reduce((sum, song) => sum + (sizes[song.key] ?? 0), 0),
  };
}

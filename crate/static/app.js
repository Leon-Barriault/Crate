// The page of Crate: which part is shown, and when it is drawn again.

import { albumPage } from "./album.js";
import { playlistPage } from "./playlist.js";
import { contentsPage } from "./contents.js";
import { h, icon, write } from "./dom.js";
import { door } from "./door.js";
import { artistPage, libraryPage, searchPage } from "./library.js";
import { playerPanel } from "./player.js";
import { openSettings } from "./settings.js";
import { attempt, busyJobs, changed, follow, onChange, post, state } from "./state.js";
import { currentLanguage, speak, t } from "./words.js";

const page = document.getElementById("page");
let shell = null; // the music and the player
let entrance = null; // shown while there is no music
let view = null;
const places = new Map(); // how far each page was scrolled

// ---- the frame around the music

function languageButton() {
  const other = currentLanguage() === "en" ? "fr" : "en";
  return h(
    "button.language",
    {
      type: "button",
      lang: other,
      title: other === "fr" ? "Français" : "English",
      "aria-label": other === "fr" ? "Français" : "English",
      onclick: async () => {
        await speak(other);
        post("settings", { language: other }).catch(() => {});
        drawAll();
      },
    },
    other.toUpperCase(),
  );
}

function buildShell() {
  const library = h("b");
  const server = h("span");
  const back = h("button.back", { type: "button", onclick: () => history.back() }, icon("back"), t("back"));
  const where = h("a.where", { href: "#/" }, library, server);
  const box = h("input", {
    type: "search",
    placeholder: t("search_hint"),
    "aria-label": t("search_hint"),
    autocomplete: "off",
    spellcheck: false,
  });
  let typing;
  box.addEventListener("input", () => {
    clearTimeout(typing);
    typing = setTimeout(() => {
      const words = box.value.trim();
      const address = words ? `#/search/${encodeURIComponent(words)}` : "#/";
      // One step back leaves the search, however long the word was.
      if (location.hash.startsWith("#/search/")) history.replaceState(null, "", address);
      else history.pushState(null, "", address);
      showView(false);
    }, 180);
  });
  const settings = h(
    "button.icon-button",
    { type: "button", title: t("settings"), "aria-label": t("settings"), onclick: openSettings },
    icon("settings"),
  );
  const notice = h("p.notice", { hidden: true });
  const place = h("div.place");
  const panel = playerPanel();
  const element = h(
    "div.app",
    {},
    h(
      "main.main",
      {},
      h("header.top", {}, back, where, h("label.search", {}, icon("search"), box), languageButton(), settings),
      notice,
      place,
    ),
    panel.element,
  );
  return {
    element,
    box,
    place,
    paint(topics) {
      const { status } = state;
      write(library, status.library || t("music"));
      write(server, status.server);
      notice.hidden = status.state === "ready";
      write(notice, status.state === "away" ? t("away_retrying", { name: status.server }) : t("looking_for", { name: status.server }));
      panel.paint(topics);
    },
    route(kind) {
      const home = kind === "albums" || kind === "artists" || kind === "playlists";
      back.hidden = home;
      where.hidden = !home;
      if (kind !== "search" && document.activeElement !== box) box.value = "";
    },
  };
}

// ---- which page

function route() {
  const [, kind = "", ...rest] = location.hash.split("/");
  const values = rest.map(decodeURIComponent);
  if (kind === "album" && values[0]) return ["album", () => albumPage(values[0], values[1])];
  if (kind === "playlist" && values[0]) return ["playlist", () => playlistPage(values[0], values[1])];
  if (kind === "artist" && values[0]) return ["artist", () => artistPage(values[0])];
  if (kind === "search" && values[0]) return ["search", () => searchPage(values.join("/"))];
  if (kind === "artists") return ["artists", () => libraryPage("artists")];
  if (kind === "playlists") return ["playlists", () => libraryPage("playlists")];
  if (kind === "player") return ["player", () => contentsPage(values.join("/"))];
  return ["albums", () => libraryPage("albums")];
}

async function showView(moveFocus) {
  if (!shell) return;
  if (view) places.set(view.address, view.scroll.scrollTop);
  view?.leave?.();
  const [kind, create] = route();
  const next = create();
  next.address = location.hash;
  view = next;
  shell.route(kind);
  shell.place.replaceChildren(next.element);
  document.querySelector(".side")?.classList.remove("open");
  wash(next.colors);
  if (kind === "search" && shell.box !== document.activeElement) {
    shell.box.value = decodeURIComponent(location.hash.slice("#/search/".length));
  }
  await next.ready;
  if (view !== next) return;
  wash(next.colors);
  next.scroll.scrollTop = places.get(next.address) ?? next.scroll.scrollTop;
  if (moveFocus) next.element.querySelector("h1")?.focus({ preventScroll: true });
}

// ---- colours of the cover, behind everything

let front = 0;
let washed = "";
function wash(colors) {
  const wanted = colors?.length === 4 ? colors.join() : "";
  if (wanted === washed) return;
  washed = wanted;
  const layers = document.getElementById("wash").children;
  front = 1 - front;
  if (wanted) {
    ["--tl", "--tr", "--bl", "--br"].forEach((name, i) => layers[front].style.setProperty(name, dim(colors[i])));
  }
  layers[front].classList.toggle("on", Boolean(wanted));
  layers[1 - front].classList.remove("on");
}

/** The same colour, dark enough for white text on top of it. */
function dim(color) {
  const parts = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16));
  const light = parts.map((p) => (p /= 255) && (p <= 0.04045 ? p / 12.92 : ((p + 0.055) / 1.055) ** 2.4));
  const luminance = 0.2126 * light[0] + 0.7152 * light[1] + 0.0722 * light[2];
  const most = 0.085; // white on this has a contrast of 7.8
  const share = luminance > most ? (most / luminance) ** (1 / 2.4) : 1;
  return `rgb(${parts.map((p) => Math.round(p * share)).join(" ")})`;
}

// ---- drawing

function drawAll() {
  shell = null;
  entrance = null;
  view = null;
  washed = "";
  document.querySelector("dialog.settings")?.remove();
  draw(new Set(["status", "library", "player", "shelf", "jobs"]));
}

function draw(topics) {
  if (!state.status) return;
  // A server that is away for a moment does not take the page away.
  const music = state.status.state === "ready" || (state.albums.length > 0 && ["connecting", "away"].includes(state.status.state));
  if (music) {
    if (!shell) {
      entrance = null;
      shell = buildShell();
      page.replaceChildren(shell.element);
      showView(false);
    }
    shell.paint(topics);
    view?.paint(topics);
  } else {
    if (!entrance) {
      shell = null;
      view = null;
      state.albums = [];
      wash(null);
      entrance = door(languageButton());
      page.replaceChildren(entrance.element);
    }
    entrance.paint();
  }
}

// ---- beginning

const closed = h("div.closed", { role: "alert", hidden: true });

async function begin() {
  await speak((navigator.language || "en").toLowerCase().startsWith("fr") ? "fr" : "en");
  onChange(async (topics) => {
    const wanted = state.status?.language;
    if (wanted && wanted !== currentLanguage() && !begin.chosen) {
      begin.chosen = true;
      await speak(wanted);
      drawAll();
      return;
    }
    begin.chosen = true;
    draw(topics);
  });
  document.body.append(closed);
  follow((lost) => {
    closed.hidden = !lost;
    if (lost) closed.replaceChildren(h("b", {}, t("closed")), h("p", {}, t("closed_more")));
  });

  addEventListener("popstate", () => showView(true));
  addEventListener("keydown", (event) => {
    const typing = event.target.matches?.("input, select, textarea");
    if (event.key === "/" && !typing && shell) {
      event.preventDefault();
      shell.box.focus();
    } else if (event.key === "Escape" && !document.querySelector("dialog[open]") && location.hash.length > 2) {
      history.back();
    }
  });
  addEventListener("beforeunload", (event) => {
    if (busyJobs().length) event.preventDefault();
  });
  let asked = Date.now();
  addEventListener("focus", () => {
    if (Date.now() - asked < 60_000 || state.status?.state !== "ready") return;
    asked = Date.now();
    attempt("refresh");
  });
  changed("status");
}

begin();

// The music: albums, artists, and what a search finds.

import { copy } from "./copying.js";
import { cover, h, icon, ring } from "./dom.js";
import { get, jobOf, onPlayer, state } from "./state.js";
import { compare, count, plain, t } from "./words.js";

const AT_ONCE = 60;
const SORTS = {
  recent: (a, b) => b.added - a.added || compare(a.title, b.title),
  artist: (a, b) => compare(a.artist, b.artist) || (a.year ?? 0) - (b.year ?? 0) || compare(a.title, b.title),
  title: (a, b) => compare(a.sort || a.title, b.sort || b.title),
  year: (a, b) => (b.year ?? 0) - (a.year ?? 0) || compare(a.title, b.title),
};

function remembered() {
  try {
    const saved = localStorage.getItem("sort");
    return saved in SORTS ? saved : "recent";
  } catch {
    return "recent";
  }
}
let sort = remembered();

export function artists() {
  const found = new Map();
  for (const album of state.albums) {
    const artist = found.get(album.artistKey) ?? { key: album.artistKey, name: album.artist, albums: [] };
    artist.albums.push(album);
    found.set(album.artistKey, artist);
  }
  return [...found.values()].sort((a, b) => compare(a.name, b.name));
}

// ---- one album in a grid

export function albumCard(album) {
  const picture = cover(album.cover, album.colors, 320);
  const button = h(
    "button.go",
    {
      type: "button",
      "aria-label": t("copy_named", { title: album.title }),
      title: t("copy_to_player"),
      onclick: () => copy(album.key, null, picture),
    },
    icon("copy"),
  );
  const progress = ring();
  const card = h(
    "article.card",
    {
      draggable: true,
      ondragstart: (event) => {
        event.dataTransfer.setData("application/x-crate-album", album.key);
        event.dataTransfer.effectAllowed = "copy";
        event.dataTransfer.setDragImage(picture, 40, 40);
      },
    },
    h(
      "a.open",
      { href: `#/album/${encodeURIComponent(album.key)}` },
      picture,
      h("b", { title: album.title }, album.title),
      h("span", {}, album.artist),
    ),
    h("div.over", {}, button, h("div.shade", {}, progress), h("div.disc", {}, icon("check"))),
  );
  card.paint = () => {
    const job = jobOf(album.key);
    const active = job && ["queued", "working", "paused"].includes(job.state);
    card.dataset.state = active ? "copying" : onPlayer(album.key) ? "there" : "";
    if (active) progress.fill(job.progress);
  };
  card.paint();
  return card;
}

export function playlistCard(playlist) {
  const picture = cover(playlist.cover, playlist.colors, 320);
  const button = h(
    "button.go",
    {
      type: "button",
      "aria-label": t("copy_named", { title: playlist.title }),
      title: t("copy_to_player"),
      onclick: () => copy(playlist.key, null, picture, "playlist"),
    },
    icon("copy"),
  );
  const progress = ring();
  const card = h(
    "article.card",
    {
      draggable: true,
      ondragstart: (event) => {
        event.dataTransfer.setData("application/x-crate-playlist", playlist.key);
        event.dataTransfer.effectAllowed = "copy";
        event.dataTransfer.setDragImage(picture, 40, 40);
      },
    },
    h(
      "a.open",
      { href: `#/playlist/${encodeURIComponent(playlist.key)}` },
      picture,
      h("b", { title: playlist.title }, playlist.title),
      h("span", {}, playlist.smart ? t("smart_playlist") : count("songs", playlist.songs)),
    ),
    h("div.over", {}, button, h("div.shade", {}, progress), h("div.disc", {}, icon("check"))),
  );
  card.paint = () => {
    const job = jobOf(playlist.key, "playlist");
    const active = job && ["queued", "working", "paused"].includes(job.state);
    card.dataset.state = active ? "copying" : onPlayer(playlist.key, "playlist") ? "there" : "";
    if (active) progress.fill(job.progress);
  };
  card.paint();
  return card;
}

function artistCard(artist) {
  const newest = [...artist.albums].sort(SORTS.year)[0];
  const path = artist.albums.find((album) => album.artistCover)?.artistCover || newest.cover;
  return h(
    "article.card",
    {},
    h(
      "a.open",
      { href: `#/artist/${encodeURIComponent(artist.key)}` },
      cover(path, newest.colors, 320),
      h("b", { title: artist.name }, artist.name),
      h("span", {}, count("albums", artist.albums.length)),
    ),
  );
}

/** A grid that grows while it is scrolled, so that 5,000 albums cost nothing. */
function grid(items, create) {
  const element = h("div.grid");
  const end = h("div.end");
  let shown = 0;
  const more = () => {
    element.append(...items.slice(shown, shown + AT_ONCE).map(create));
    shown += AT_ONCE;
    if (shown >= items.length) watcher.disconnect();
  };
  const watcher = new IntersectionObserver((entries) => entries.some((e) => e.isIntersecting) && more(), {
    rootMargin: "800px",
  });
  more();
  if (shown < items.length) watcher.observe(end);
  return h("div", {}, element, end);
}

const paintCards = (root) => root.querySelectorAll(".card").forEach((card) => card.paint?.());

// ---- pages

export function libraryPage(which) {
  const albums = which === "albums";
  const playlists = which === "playlists";
  const tab = (name, href) =>
    h(
      "a.tab",
      { href, "aria-current": which === name ? "page" : null },
      t(name === "albums" ? "tab_albums" : name === "artists" ? "tab_artists" : "tab_playlists"),
    );
  const select = h(
    "select",
    {
      "aria-label": t("sort"),
      onchange: () => {
        sort = select.value;
        try {
          localStorage.setItem("sort", sort);
        } catch {
          // The choice then lasts until the window is closed.
        }
        draw();
      },
    },
    Object.entries({ recent: t("sort_recent"), artist: t("sort_artist"), title: t("sort_title"), year: t("sort_year") }).map(
      ([value, label]) => h("option", { value, selected: value === sort }, label),
    ),
  );
  const content = h("div.scroll");
  const draw = () => {
    const items = playlists
      ? [...state.playlists].sort(sort === "title" ? SORTS.title : SORTS.recent)
      : albums
        ? [...state.albums].sort(SORTS[sort])
        : artists();
    const empty = playlists ? t("playlists_empty") : t("library_empty");
    content.replaceChildren(
      items.length ? grid(items, playlists ? playlistCard : albums ? albumCard : artistCard) : h("p.empty", {}, empty),
    );
  };
  draw();
  return {
    element: h(
      "section.view",
      { "aria-label": t(playlists ? "tab_playlists" : albums ? "tab_albums" : "tab_artists") },
      h(
        "div.tabs",
        {},
        h(
          "nav",
          { "aria-label": t("music") },
          tab("albums", "#/"),
          tab("artists", "#/artists"),
          tab("playlists", "#/playlists"),
        ),
        (albums || playlists) && h("label.sort", {}, select, icon("down")),
      ),
      content,
    ),
    scroll: content,
    paint(topics) {
      if (topics.has("library")) draw();
      paintCards(content);
    },
  };
}

export function artistPage(key) {
  const content = h("div.scroll");
  const view = {
    element: h("section.view", {}, content),
    scroll: content,
    colors: null,
    paint(topics) {
      if (topics.has("library")) draw();
      paintCards(content);
    },
  };
  const draw = () => {
    const artist = artists().find((a) => a.key === key);
    if (!artist) {
      content.replaceChildren(h("p.empty", {}, t("error_not_found")));
      return;
    }
    const albums = [...artist.albums].sort(SORTS.year);
    const path = albums.find((album) => album.artistCover)?.artistCover || albums[0].cover;
    view.colors = albums[0].colors;
    const copyAll = h(
      "button.pill",
      {
        type: "button",
        onclick: async () => {
          for (const album of albums) if (!onPlayer(album.key)) await copy(album.key);
        },
      },
      icon("copy"),
      t("copy_all"),
    );
    content.replaceChildren(
      h(
        "header.artist",
        {},
        cover(path, albums[0].colors, 320),
        h("div", {}, h("h1", { tabIndex: -1 }, artist.name), h("p", {}, count("albums", albums.length)), copyAll),
      ),
      grid(albums, albumCard),
    );
  };
  draw();
  return view;
}

export function searchPage(words) {
  const content = h("div.scroll");
  const wanted = plain(words).split(/\s+/).filter(Boolean);
  const matches = (text) => wanted.every((word) => plain(text).includes(word));
  const asked = new AbortController();
  let songs = null;

  const songRow = ({ album, ...song }) =>
    h(
      "a.found",
      { href: `#/album/${encodeURIComponent(album.key)}/${encodeURIComponent(song.key)}` },
      cover(album.cover, album.colors, 96),
      h("span", {}, h("b", {}, song.title), h("small", {}, t("song_by", { artist: song.artist, album: album.title }))),
    );
  const part = (title, body) => h("section.part", {}, h("h2", {}, title), body);
  const draw = () => {
    const albums = state.albums.filter((album) => matches(`${album.title} ${album.artist}`)).sort(SORTS.artist);
    const people = artists().filter((artist) => matches(artist.name));
    const lists = state.playlists.filter((playlist) => matches(playlist.title)).sort(SORTS.title);
    const parts = [
      albums.length && part(t("tab_albums"), grid(albums, albumCard)),
      people.length && part(t("tab_artists"), grid(people, artistCard)),
      lists.length && part(t("tab_playlists"), grid(lists, playlistCard)),
      songs?.length && part(t("songs_found"), h("div.songs-found", {}, songs.map(songRow))),
    ].filter(Boolean);
    if (parts.length) content.replaceChildren(...parts);
    else content.replaceChildren(h("p.empty", {}, songs === null ? t("searching") : t("nothing_found", { words })));
  };
  draw();
  get("search", { q: words }, asked.signal)
    .then((found) => found.songs)
    .catch(() => [])
    .then((found) => {
      if (asked.signal.aborted) return;
      songs = found;
      draw();
    });
  return {
    element: h("section.view", { "aria-label": t("search") }, content),
    scroll: content,
    leave: () => asked.abort(),
    paint(topics) {
      if (topics.has("library")) draw();
      paintCards(content);
    },
  };
}

// What is on the player: every album and every song, how much room each takes,
// and a way to take it off.

import { cover, h, icon, keyed, write } from "./dom.js";
import { removal } from "./removal.js";
import { attempt, busyJobs, get, state } from "./state.js";
import { compare, count, size, t } from "./words.js";

const SORTS = {
  artist: (a, b) => compare(a.artist, b.artist) || compare(a.title, b.title),
  title: (a, b) => compare(a.title, b.title),
  size: (a, b) => b.size - a.size,
};
let sort = "artist";

export function contentsPage(wanted) {
  const sum = h("p");
  const select = h(
    "select",
    { "aria-label": t("sort") },
    Object.entries({ artist: t("sort_artist"), title: t("sort_title"), size: t("sort_size") }).map(([value, label]) =>
      h("option", { value, selected: value === sort }, label),
    ),
  );
  select.addEventListener("change", () => {
    sort = select.value;
    draw();
  });
  const sorting = h("label.sort", {}, select, icon("down"));
  const albums = h("div");
  const empty = h("p.empty", {}, t("opening"));
  const loose = h("ol.held-songs");
  const folders = h("div");
  const others = h("section.part", { hidden: true }, h("h2", {}, t("other_songs")), h("p", {}, t("other_songs_note")), loose, folders);
  const content = h("div.scroll", {}, empty, albums, others);
  const title = h("h1", { tabIndex: -1 }, t("on_the_player"));
  let known = null;
  let latest = 0;

  async function read() {
    const mine = ++latest;
    const answer = await get("contents").catch(() => null);
    if (!answer || mine !== latest) return; // newer news is on its way
    known = answer;
    draw();
  }

  function draw() {
    const here = Boolean(state.player.current) && known;
    const list = here ? [...known.albums].sort(SORTS[sort]) : [];
    const lists = here ? [...(known.playlists ?? [])].sort(SORTS[sort] ?? SORTS.title) : [];
    const groups = here ? known.others : [];
    const all = [...list, ...lists, ...groups];
    const songs = all.reduce((n, group) => n + group.songs.length, 0);
    const bytes = all.reduce((n, group) => n + group.size, 0);
    write(
      sum,
      here
        ? t("albums_songs_size", { albums: count("albums", list.length), songs: count("songs", songs), size: size(bytes) })
        : "",
    );
    sorting.hidden = list.length + lists.length < 2;
    empty.hidden = all.length > 0;
    if (known || !state.player.current) write(empty, state.player.current ? t("nothing_yet") : t("plug_in"));
    const busy = new Set(busyJobs().map((job) => `${job.album.kind ?? "album"}:${job.album.key}`));
    keyed(
      albums,
      [...list, ...lists],
      (album) => album.id,
      (item) => (item.kind === "playlist" ? heldPlaylist(item) : heldAlbum(item)),
      (row, album) => row.paint(album, busy.has(`${album.kind ?? "album"}:${album.key}`)),
    );
    others.hidden = !groups.length;
    const root = groups.find((group) => !group.folder);
    keyed(loose, root?.songs ?? [], (song) => song.key, otherSong, (row, song) => row.paint(song));
    keyed(folders, groups.filter((group) => group.folder), (group) => group.folder, otherFolder, (row, group) => row.paint(group));
  }

  return {
    element: h(
      "section.view.contents",
      {},
      h("div.tabs", {}, h("div", {}, title, sum), sorting),
      content,
    ),
    scroll: content,
    colors: null,
    ready: Promise.all([attempt("look"), read()]).then(() => {
      const row = [...albums.children].find((child) => child.dataset.key === wanted);
      row?.open(true);
      row?.scrollIntoView({ block: "nearest" });
    }),
    paint(topics) {
      if (topics.has("shelf") || topics.has("player")) read();
      else if (known) draw();
    },
  };
}

/** Something that holds songs: it opens, and shows them. */
function held(picture, name, below, tools, songRow, after) {
  const amount = h("span.held-count");
  const songs = h("ol.held-songs");
  const inside = h("div", { hidden: true }, songs, after);
  const button = h(
    "button.held-open",
    { type: "button", "aria-expanded": "false" },
    picture,
    h("span.what", {}, h("b", {}, name), below && h("small", {}, below)),
    amount,
    icon("down"),
  );
  const element = h("section.held", {}, h("div.held-row", {}, button, tools), inside);
  let group = null;
  let busy = false;
  const fill = () => {
    if (!inside.hidden) keyed(songs, group.songs, (song) => song.key, songRow, (row, song) => row.paint(song, busy));
  };
  element.open = (open) => {
    inside.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    fill();
  };
  button.addEventListener("click", () => element.open(inside.hidden));
  element.paint = (now, isBusy = false) => {
    [group, busy] = [now, isBusy];
    write(amount, count("songs", group.songs.length));
    tools.paint(size(group.size), busy, group.songs.length);
    fill();
  };
  return element;
}

function heldAlbum(album) {
  const row = (song) => {
    const tools = removal(song.title, () => attempt("remove", { album: album.id, songs: [song.key] }));
    const line = h("li.held-song", {}, h("span.n", {}, song.number), h("b", {}, song.title), tools);
    line.paint = (now, busy) => tools.paint(size(now.size), busy);
    return line;
  };
  return held(
    cover(album.cover, album.colors, 96),
    album.title,
    album.artist,
    removal(album.title, () => attempt("remove", { album: album.id })),
    row,
    h("a.text", { href: `#/album/${encodeURIComponent(album.key)}` }, t("in_the_library")),
  );
}

function heldPlaylist(playlist) {
  const row = (song) => {
    const tools = removal(song.title, () => attempt("remove", { album: playlist.id, songs: [song.key] }));
    const line = h("li.held-song", {}, h("span.n", {}, song.number), h("b", {}, song.title), tools);
    line.paint = (now, busy) => tools.paint(size(now.size), busy);
    return line;
  };
  return held(
    cover(playlist.cover, playlist.colors, 96),
    playlist.title,
    t("tab_playlists"),
    removal(playlist.title, () => attempt("remove", { album: playlist.id })),
    row,
    h("a.text", { href: `#/playlist/${encodeURIComponent(playlist.key)}` }, t("in_the_library_playlist")),
  );
}

// Songs that Crate did not copy. It cannot bring them back.
const deleteForGood = (songs) => attempt("remove-others", { songs: songs.map((song) => song.key) });

function otherSong(song) {
  const tools = removal(song.title, () => deleteForGood([song]), true);
  const line = h("li.held-song", {}, h("span.n", {}, icon("note")), h("b", {}, song.title), tools);
  line.paint = (now) => tools.paint(size(now.size));
  return line;
}

function otherFolder(group) {
  const parts = group.folder.split("/");
  const name = parts.pop();
  let songs = group.songs; // the ones that the question speaks of
  const tools = removal(name, () => deleteForGood(songs), true);
  const element = held(h("span.cover", {}, icon("folder")), name, parts.join(", "), tools, otherSong);
  const paint = element.paint;
  element.paint = (now) => {
    songs = now.songs;
    paint(now);
  };
  return element;
}

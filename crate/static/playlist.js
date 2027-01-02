// The page of one playlist.

import { copy, progressOf } from "./copying.js";
import { cover, h, icon, ring, write } from "./dom.js";
import { removal } from "./removal.js";
import { attempt, busyJobs, get, jobOf, onPlayer, Refusal, state } from "./state.js";
import { clock, count, duration, problem, size, t, timeLeft } from "./words.js";

export function playlistPage(key, songKey) {
  const content = h("div.scroll", {}, h("p.empty", {}, t("opening")));
  const known = state.playlists.find((playlist) => playlist.key === key);
  const view = {
    element: h("section.view.album", {}, content),
    scroll: content,
    colors: known?.colors,
    paint: () => {},
    ready: null,
  };
  view.ready = get("playlist", { key })
    .then((page) => {
      view.colors = page.colors;
      view.paint = show(content, page, songKey);
      view.paint();
    })
    .catch((error) => {
      const text = error instanceof Refusal ? problem(error.error) : t("error_closed");
      content.replaceChildren(h("p.empty", {}, text));
    });
  return view;
}

function show(content, page, songKey) {
  const picture = cover(page.cover, page.colors, 640);
  const action = bigButton(page, picture);
  const rows = [];
  const list = h("ol.songs");
  page.songs.forEach((song, index) => {
    const row = songRow(page, song, picture, index + 1);
    rows.push(row);
    list.append(row);
  });
  const seconds = page.songs.reduce((sum, song) => sum + song.seconds, 0);
  content.replaceChildren(
    h(
      "header.hero",
      {},
      picture,
      h(
        "div",
        {},
        h("h1", { tabIndex: -1, class: page.title.length > 34 ? "long" : null }, page.title),
        page.smart && h("p.about", {}, t("smart_playlist")),
        action,
      ),
    ),
    h(
      "div.sum",
      {},
      h("span", {}, t("songs_and_time", { songs: count("songs", page.songs.length), time: duration(seconds) })),
    ),
    list,
  );
  if (songKey) {
    const row = rows.find((r) => r.song.item === songKey);
    row?.classList.add("wanted");
    row?.scrollIntoView({ block: "center" });
  }
  return () => {
    action.paint();
    rows.forEach((row) => row.paint());
  };
}

function bigButton(page, picture) {
  const progress = ring();
  const face = h("span.face", {}, icon("copy"), icon("check"), progress);
  const title = h("b");
  const detail = h("span");
  const button = h("button.act", { type: "button" }, face, h("span.say", {}, title, detail));
  const stop = h("button.text", { type: "button" }, t("cancel"));
  const remove = h("button.text", { type: "button" }, t("remove"));
  const row = h("div.actions", {}, button, stop, remove);

  button.addEventListener("click", () => {
    if (button.dataset.state === "ready") copy(page.key, null, picture, "playlist");
  });
  stop.addEventListener("click", () => attempt("cancel", { job: jobOf(page.key, "playlist")?.id }));
  let sure = false;
  remove.addEventListener("click", () => {
    const [id] = Object.entries(state.shelf).find(([, entry]) => entry.key === page.key && entry.kind === "playlist") ?? [];
    if (sure && id) attempt("remove", { album: id });
    sure = !sure;
    row.paint();
  });
  remove.addEventListener("blur", () => {
    sure = false;
    row.paint();
  });

  row.paint = () => {
    const job = jobOf(page.key, "playlist");
    const active = job && ["queued", "working", "paused"].includes(job.state);
    const { missing, there, any, bytes } = progressOf(page, "playlist");
    let [kind, head, line] = ["ready", t("copy_to_player"), ""];
    if (active) {
      kind = "copying";
      progress.fill(job.progress);
      head = { queued: t("state_waiting"), paused: t("state_unplugged") }[job.state] ?? t("state_copying");
      line = [t("done_of", { done: job.done, songs: count("songs", job.total) }), timeLeft(job.left)]
        .filter(Boolean)
        .join(", ");
    } else if (!missing.length) {
      kind = "there";
      head = t("on_the_player");
      line = t("songs_and_size", { songs: count("songs", there), size: size(onPlayer(page.key, "playlist")?.size ?? 0) });
    } else {
      if (there) head = count("copy_rest", missing.length);
      else if (any) head = t("copy_again");
      const amount = { songs: count("songs", missing.length), size: size(bytes) };
      line = state.status.format === "original" ? t("about_size", amount) : t("about_size_mp3", amount);
      if (!state.player.current) [kind, line] = ["alone", t("plug_in_short")];
    }
    button.dataset.state = kind;
    button.setAttribute("aria-disabled", String(kind !== "ready"));
    write(title, head);
    write(detail, line);
    stop.hidden = !active;
    remove.hidden = active || !any || !state.player.current;
    write(remove, sure ? t("remove_sure") : t("remove"));
    remove.classList.toggle("sure", sure);
  };
  return row;
}

function songRow(page, song, picture, place) {
  const progress = ring();
  const button = h(
    "button.one",
    {
      type: "button",
      title: t("copy_to_player"),
      "aria-label": t("copy_named", { title: song.title }),
      onclick: () => copy(page.key, [song.item], picture, "playlist"),
    },
    icon("copy"),
  );
  const mark = h("span.mark", {}, icon("check"), icon("alert"), progress, button);
  const off = removal(song.title, () => {
    const [id] = Object.entries(state.shelf).find(([, entry]) => entry.key === page.key && entry.kind === "playlist") ?? [];
    return attempt("remove", { album: id, songs: [song.item] });
  });
  const row = h(
    "li.song",
    {},
    h("span.n", {}, String(place)),
    h("span.name", {}, h("b", {}, song.title), h("small", {}, t("song_by", { artist: song.artist, album: song.album.title }))),
    h("span.time", {}, clock(song.seconds)),
    mark,
    off,
  );
  row.song = song;
  row.paint = () => {
    const step = jobOf(page.key, "playlist")?.songs[song.item];
    const there = onPlayer(page.key, "playlist")?.songs[song.item] === state.status.format;
    let kind = there ? "there" : "";
    if (step && !there) kind = { waiting: "waiting", failed: "failed", done: "" }[step.state] ?? "copying";
    mark.dataset.state = kind;
    off.hidden = kind !== "there" || !state.player.current;
    off.paint("", busyJobs().some((job) => job.album.key === page.key && job.album.kind === "playlist"));
    mark.title = { there: t("on_the_player"), waiting: t("state_waiting"), failed: problem(step?.error) }[kind] ?? "";
    if (kind === "copying") progress.fill(step.progress);
  };
  return row;
}

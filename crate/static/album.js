// The page of one album.

import { copy, progressOf } from "./copying.js";
import { cover, h, icon, ring, write } from "./dom.js";
import { removal } from "./removal.js";
import { attempt, busyJobs, get, jobOf, onPlayer, Refusal, state } from "./state.js";
import { clock, count, duration, problem, size, t, timeLeft } from "./words.js";

export function albumPage(key, songKey) {
  const content = h("div.scroll", {}, h("p.empty", {}, t("opening")));
  const known = state.albums.find((album) => album.key === key);
  const view = {
    element: h("section.view.album", {}, content),
    scroll: content,
    colors: known?.colors,
    paint: () => {},
    ready: null,
  };
  view.ready = get("album", { key })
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
  const several = page.discs > 1;
  const rows = [];
  const list = h("ol.songs");
  let disc = 0;
  for (const song of page.songs) {
    if (several && song.disc !== disc) {
      disc = song.disc;
      list.append(h("li.disc-name", {}, t("disc", { n: disc })));
    }
    const row = songRow(page, song, picture);
    rows.push(row);
    list.append(row);
  }
  const about = [page.year, page.label].filter(Boolean).join(", ");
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
        h("a.by", { href: `#/artist/${encodeURIComponent(page.artistKey)}` }, page.artist),
        about && h("p.about", {}, about),
        action,
      ),
    ),
    h(
      "div.sum",
      {},
      h("span", {}, t("songs_and_time", { songs: count("songs", page.songs.length), time: duration(seconds) })),
      page.quality && h("span.quality", { title: t("quality_on_server") }, page.quality),
    ),
    list,
  );
  if (songKey) {
    const row = rows.find((r) => r.song.key === songKey);
    row?.classList.add("wanted");
    row?.scrollIntoView({ block: "center" });
  }
  return () => {
    action.paint();
    rows.forEach((row) => row.paint());
  };
}

/** One round button. What it says is always what it does. */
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
    if (button.dataset.state === "ready") copy(page.key, null, picture);
  });
  stop.addEventListener("click", () => attempt("cancel", { job: jobOf(page.key)?.id }));
  let sure = false;
  remove.addEventListener("click", () => {
    const [id] = Object.entries(state.shelf).find(([, album]) => album.key === page.key) ?? [];
    if (sure && id) attempt("remove", { album: id });
    sure = !sure;
    row.paint();
  });
  remove.addEventListener("blur", () => {
    sure = false;
    row.paint();
  });

  row.paint = () => {
    const job = jobOf(page.key);
    const active = job && ["queued", "working", "paused"].includes(job.state);
    const { missing, there, any, bytes } = progressOf(page);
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
      line = t("songs_and_size", { songs: count("songs", there), size: size(onPlayer(page.key)?.size ?? 0) });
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

function songRow(page, song, picture) {
  const progress = ring();
  const button = h(
    "button.one",
    {
      type: "button",
      title: t("copy_to_player"),
      "aria-label": t("copy_named", { title: song.title }),
      onclick: () => copy(page.key, [song.key], picture),
    },
    icon("copy"),
  );
  const mark = h("span.mark", {}, icon("check"), icon("alert"), progress, button);
  const off = removal(song.title, () => {
    const [album] = Object.entries(state.shelf).find(([, entry]) => entry.key === page.key) ?? [];
    return attempt("remove", { album, songs: [song.key] });
  });
  const row = h(
    "li.song",
    {},
    h("span.n", {}, song.number ?? ""),
    h("span.name", {}, h("b", {}, song.title), page.compilation && h("small", {}, song.artist)),
    h("span.time", {}, clock(song.seconds)),
    mark,
    off,
  );
  row.song = song;
  row.paint = () => {
    const step = jobOf(page.key)?.songs[song.key];
    const there = onPlayer(page.key)?.songs[song.key] === state.status.format;
    let kind = there ? "there" : "";
    if (step && !there) kind = { waiting: "waiting", failed: "failed", done: "" }[step.state] ?? "copying";
    mark.dataset.state = kind;
    off.hidden = kind !== "there" || !state.player.current;
    off.paint("", busyJobs().some((job) => job.album.key === page.key));
    mark.title = { there: t("on_the_player"), waiting: t("state_waiting"), failed: problem(step?.error) }[kind] ?? "";
    if (kind === "copying") progress.fill(step.progress);
  };
  return row;
}

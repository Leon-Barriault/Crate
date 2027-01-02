// The MP3 player on the right: what is on it, what is on its way, and room left.

import { copy } from "./copying.js";
import { cover, h, icon, keyed, write } from "./dom.js";
import { asking } from "./removal.js";
import { attempt, busyJobs, justDone, state } from "./state.js";
import { compare, count, problem, size, t, timeLeft } from "./words.js";

const KEYS = ["M18 6v12l-8-6zM7 6h2.4v12H7z", "M5 6v12l8-6zM15 6h2.4v12H15zM19 6h2.4v12H19z", "M6 6v12l8-6zM14.6 6H17v12h-2.4z"];

export const nameOf = (drive) => drive.name || t("mp3_player");

/** The drawing of the player. It hangs from its cable; its display is live. */
export function device() {
  const screen = h("div.screen");
  const keys = h("div.keys", {}, KEYS.map((shape) => {
    const key = icon("record");
    key.replaceChildren(Object.assign(document.createElementNS(key.namespaceURI, "path")));
    key.firstChild.setAttribute("d", shape);
    return h("i", {}, key);
  }));
  const element = h(
    "div.device",
    { "aria-hidden": "true" },
    h("div.cable"),
    h("div.plug"),
    h("div.body", {}, h("div.glass", {}, screen), keys, h("div.led")),
  );
  return { element, screen };
}

export function playerPanel() {
  const { element: drawing, screen } = device();
  const shown = display(screen);
  const name = h("b");
  const letter = h("span");
  const eject = h("button.icon-button", { type: "button", title: t("eject"), "aria-label": t("eject") }, icon("eject"));
  eject.addEventListener("click", async () => {
    eject.disabled = true;
    await attempt("eject");
    eject.disabled = false;
  });
  const choice = h("select", { "aria-label": t("choose_player") });
  choice.addEventListener("change", () => attempt("player", { id: choice.value }));
  const bar = { others: h("i.others"), ours: h("i.ours"), coming: h("i.coming") };
  const space = h("div.space", {}, bar.others, bar.ours, bar.coming);
  const free = h("p.free");
  const jobs = h("div.list");
  const jobsTitle = h("h2");
  const jobsPart = h("section", { hidden: true }, jobsTitle, jobs);
  const albums = h("div.list");
  const albumCount = h("span");
  const all = h("a", { href: "#/player" }, t("on_the_player"), albumCount, icon("forward"));
  const albumsPart = h("section", {}, h("h2", {}, all), albums);
  const rest = h("a.rest", { href: "#/player" });
  const inside = h("a.inside", {}, drawing);
  const alone = h("div.alone", {}, h("b", {}, t("plug_in")), h("p", {}, t("plug_in_help")));
  const here = h("div.here", {}, h("div.who", {}, name, letter, choice, eject), space, free);
  const sheet = h("div.sheet", {}, inside, alone, here, jobsPart, albumsPart, rest);

  const mini = h("span.mini", {}, h("span.window"), h("i"));
  const dockTitle = h("b");
  const dockLine = h("span");
  const dockBar = h("i");
  const dock = h(
    "button.dock",
    { type: "button", "aria-expanded": "false" },
    mini,
    h("span.dock-text", {}, dockTitle, dockLine, h("span.bar", {}, dockBar)),
    icon("up"),
  );
  const side = h("aside.side", { "aria-label": t("mp3_player") }, dock, sheet);
  dock.addEventListener("click", () => {
    dock.setAttribute("aria-expanded", String(side.classList.toggle("open")));
  });

  // An album can be dragged onto the player.
  const carries = (event) =>
    event.dataTransfer.types.includes("application/x-crate-album") ||
    event.dataTransfer.types.includes("application/x-crate-playlist");
  side.addEventListener("dragover", (event) => {
    if (!carries(event)) return;
    event.preventDefault();
    event.dataTransfer.dropEffect = "copy";
    side.classList.add("over");
  });
  side.addEventListener("dragleave", (event) => {
    if (!side.contains(event.relatedTarget)) side.classList.remove("over");
  });
  side.addEventListener("drop", (event) => {
    side.classList.remove("over");
    if (event.dataTransfer.types.includes("application/x-crate-playlist")) {
      copy(event.dataTransfer.getData("application/x-crate-playlist"), null, null, "playlist");
    } else if (carries(event)) copy(event.dataTransfer.getData("application/x-crate-album"));
  });

  function paint() {
    const { current, all: drives, others } = state.player;
    const busy = busyJobs();
    const active = busy.find((job) => job.state !== "queued") ?? busy[0];
    const shelf = Object.entries(state.shelf).sort(
      ([, a], [, b]) => compare(a.artist, b.artist) || compare(a.title, b.title),
    );
    // An album on its way is in the list above. It arrives here when it is done.
    const list = shelf.filter(
      ([, album]) => !busy.some((job) => job.album.key === album.key && (job.album.kind ?? "album") === (album.kind ?? "album")),
    );

    drawing.dataset.state = current ? (active ? "busy" : "idle") : "none";
    side.classList.toggle("unplugged", !current);
    alone.hidden = Boolean(current);
    here.hidden = !current;
    if (current) {
      inside.href = "#/player";
      inside.title = inside.ariaLabel = t("see_player");
    } else {
      for (const name of ["href", "title", "aria-label"]) inside.removeAttribute(name);
    }
    albumsPart.hidden = !current;
    if (current) {
      write(name, nameOf(current));
      write(letter, current.letter);
      choice.hidden = drives.length < 2;
      letter.hidden = !choice.hidden;
      keyed(choice, drives, (d) => d.id, (d) => h("option", { value: d.id }), (option, d) => write(option, d.letter));
      choice.value = current.id;
      const ours = shelf.reduce((sum, [, album]) => sum + album.size, 0);
      const coming = busy.reduce((sum, job) => sum + job.bytes, 0);
      const used = current.total - current.free;
      const part = (bytes) => `${Math.max(0, Math.min(100, (bytes / current.total) * 100))}%`;
      bar.others.style.width = part(used - ours);
      bar.ours.style.width = part(ours);
      bar.coming.style.width = part(Math.min(coming, current.free));
      write(free, t("free_of", { free: size(current.free), total: size(current.total) }));
    }
    shown(current, active, shelf);

    jobsPart.hidden = !state.jobs.some((job) => job.state !== "done");
    write(jobsTitle, active ? t("copying") : t("not_copied"));
    keyed(jobs, state.jobs.filter((job) => job.state !== "done"), (job) => job.id, jobRow, (row, job) => row.paint(job));
    write(
      albumCount,
      t("albums_and_playlists", {
        albums: count("albums", list.filter(([, item]) => (item.kind ?? "album") === "album").length),
        playlists: count("playlists", list.filter(([, item]) => item.kind === "playlist").length),
      }),
    );
    keyed(albums, list, ([id]) => id, shelfRow, (row, item) => row.paint(item));
    rest.hidden = !current || (!others.songs && (list.length > 0 || busy.length > 0));
    write(rest, others.songs ? count("others", others.songs, { size: size(others.bytes) }) : t("nothing_yet"));

    // The same, for a narrow window.
    const job = active ?? justDone();
    const path = job?.album.cover ?? "";
    if (mini.dataset.cover !== path) {
      mini.dataset.cover = path;
      mini.firstChild.replaceChildren(...(job ? [cover(path, job.album.colors, 96)] : []));
    }
    dock.dataset.state = active ? "busy" : current ? "idle" : "none";
    dockBar.style.width = active ? `${active.progress * 100}%` : "0";
    if (active) {
      write(dockTitle, t("copying_named", { title: active.album.title }));
      write(dockLine, jobLine(active));
    } else {
      write(dockTitle, current ? nameOf(current) : t("plug_in"));
      write(dockLine, current ? t("free_of", { free: size(current.free), total: size(current.total) }) : t("plug_in_short"));
    }
  }
  return { element: side, paint };
}

/** What the display of the player shows. */
function display(screen) {
  const big = h("b");
  const free = h("span", {}, t("free"));
  const level = h("i");
  const has = h("p");
  const idle = h("div.idle", {}, big, free, h("div.bar", {}, level), has);
  const picture = h("div.picture");
  const done = h("span");
  const percent = h("span");
  const progress = h("i");
  const busy = h("div.busy", {}, picture, h("div.under", {}, h("div.line", {}, done, percent), h("div.bar", {}, progress)), h("div.tick", {}, icon("check")));
  screen.append(idle, busy);
  let seen = "";
  return (current, active, list) => {
    const job = active ?? justDone();
    screen.dataset.show = !current ? "off" : job ? (active ? "busy" : "done") : "idle";
    if (current) {
      write(big, size(current.free));
      level.style.width = `${((current.total - current.free) / current.total) * 100}%`;
      const songs = list.reduce((sum, [, album]) => sum + Object.keys(album.songs).length, 0);
      write(has, list.length ? t("albums_and_songs", { albums: count("albums", list.length), songs: count("songs", songs) }) : t("nothing_yet"));
    }
    if (!job) return;
    if (seen !== job.album.cover) {
      seen = job.album.cover;
      picture.replaceChildren(cover(job.album.cover, job.album.colors, 320));
    }
    write(done, t("part_of", { done: job.done, total: job.total }));
    write(percent, t("percent", { n: Math.floor(job.progress * 100) }));
    progress.style.width = `${job.progress * 100}%`;
  };
}

function jobLine(job) {
  if (job.state === "queued") return t("waiting_songs", { songs: count("songs", job.total) });
  if (job.state === "paused") return t("unplugged_line");
  return [t("part_of", { done: job.done, total: job.total }), timeLeft(job.left)].filter(Boolean).join(", ");
}

function jobRow(job) {
  const line = h("small");
  const again = h("button.icon-button", { type: "button", title: t("try_again"), "aria-label": t("try_again") }, icon("again"));
  again.addEventListener("click", () => attempt("retry", { job: job.id }));
  const stop = h("button.icon-button", { type: "button" }, icon("close"));
  stop.addEventListener("click", () => attempt("cancel", { job: job.id }));
  const row = h(
    "div.row",
    {},
    cover(job.album.cover, job.album.colors, 96),
    h(
      "a.what",
      { href: `#/${job.album.kind === "playlist" ? "playlist" : "album"}/${encodeURIComponent(job.album.key)}` },
      h("b", {}, job.album.title),
      line,
    ),
    h("span.tools", {}, again, stop),
  );
  row.paint = (now) => {
    const failed = now.state === "failed";
    row.classList.toggle("failed", failed);
    // Which songs, and why. One reason is enough: it is nearly always the same.
    const why = Object.values(now.songs).find((song) => song.error)?.error;
    write(line, failed ? [problem(now.error), problem(why)].filter(Boolean).join(" ") : jobLine(now));
    again.hidden = !failed;
    const label = failed ? t("dismiss") : t("cancel");
    stop.title = label;
    stop.setAttribute("aria-label", t("named", { action: label, title: job.album.title }));
  };
  return row;
}

function shelfRow([id, album]) {
  const amount = h("em");
  const artist = h("small");
  const remove = h(
    "button.icon-button",
    { type: "button", title: t("remove"), "aria-label": t("named", { action: t("remove"), title: album.title }) },
    icon("remove"),
  );
  const yes = h("button.text.sure", { type: "button" }, t("remove"));
  const no = h("button.text", { type: "button" }, t("keep"));
  const question = h("div.question", { hidden: true }, h("span", {}, t("remove_question")), yes, no);
  const usual = h("a.what", { href: `#/player/${encodeURIComponent(id)}` }, h("b", {}, album.title), artist);
  const tools = h("span.tools", {}, amount, remove);
  const row = h("div.row", {}, cover(album.cover, album.colors, 96), usual, question, tools);
  const ask = asking(question, [usual, tools], no, remove);
  remove.addEventListener("click", () => ask(true));
  no.addEventListener("click", () => ask(false));
  row.addEventListener("focusout", (event) => {
    // Looking elsewhere is not a yes.
    if (!question.hidden && !row.contains(event.relatedTarget)) ask(false, false);
  });
  yes.addEventListener("click", async () => {
    yes.disabled = true;
    if (!(await attempt("remove", { album: id }))) ask(false);
    yes.disabled = false;
  });
  row.paint = ([, now]) => {
    write(artist, now.artist);
    write(amount, size(now.size));
  };
  return row;
}

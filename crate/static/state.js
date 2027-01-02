// What the page knows, and how it asks for more.

import { problem, t } from "./words.js";

export const state = {
  status: null,
  player: { current: null, all: [], others: { songs: 0, bytes: 0 } },
  shelf: {},
  jobs: [],
  albums: [],
  playlists: [],
};

const listeners = new Set();
let planned = false;

/** Run a function whenever something changed, at most once per frame. */
export function onChange(listener) {
  listeners.add(listener);
}

export function changed(topic) {
  pending.add(topic);
  if (planned) return;
  planned = true;
  requestAnimationFrame(() => {
    planned = false;
    const topics = new Set(pending);
    pending.clear();
    listeners.forEach((listener) => listener(topics));
  });
}
const pending = new Set();

export class Refusal extends Error {
  constructor(error) {
    super(error.key);
    this.error = error;
  }
}

async function answer(reply) {
  const body = await reply.json().catch(() => ({}));
  if (!reply.ok) throw new Refusal(body.error ?? { key: "error_unexpected", values: {} });
  return body;
}

export async function get(path, query = {}, signal) {
  const address = `/api/${path}?${new URLSearchParams(query)}`;
  return answer(await fetch(address, { signal }));
}

export async function post(path, body = {}) {
  const headers = { "Content-Type": "application/json" };
  return answer(await fetch(`/api/${path}`, { method: "POST", headers, body: JSON.stringify(body) }));
}

/** Say one short thing at the bottom of the window. */
let quiet;
export function say(text) {
  const said = document.getElementById("said");
  said.textContent = text;
  said.classList.add("on");
  clearTimeout(quiet);
  quiet = setTimeout(() => said.classList.remove("on"), 5000);
}

/** Do what a button asks, and say why when it cannot be done. */
export async function attempt(path, body) {
  try {
    return await post(path, body);
  } catch (error) {
    say(error instanceof Refusal ? problem(error.error) : t("error_closed"));
    return null;
  }
}

/** Follow the news of Crate for as long as the window is open. */
export function follow(onLost) {
  let lost;
  const news = new EventSource("/api/events");
  for (const topic of ["status", "player", "shelf", "jobs"]) {
    news.addEventListener(topic, (event) => {
      state[topic] = JSON.parse(event.data);
      if (topic === "jobs") noteFinished();
      changed(topic);
    });
  }
  news.addEventListener("library", async () => {
    try {
      state.albums = await get("library");
      state.playlists = await get("playlists");
      changed("library");
    } catch {
      // The next piece of news says what happened.
    }
  });
  news.addEventListener("open", () => {
    clearTimeout(lost);
    lost = null;
    onLost(false);
  });
  news.addEventListener("error", () => {
    lost ??= setTimeout(() => onLost(true), 4000);
  });
}

// ---- questions that several parts of the page ask

export const busyJobs = () => state.jobs.filter((job) => ["queued", "working", "paused"].includes(job.state));

export const jobOf = (key, kind = "album") =>
  state.jobs.find((job) => job.album.key === key && (job.album.kind ?? "album") === kind && job.state !== "done") ??
  state.jobs.find((job) => job.album.key === key && (job.album.kind ?? "album") === kind);

// The display of the player shows a finished album for a moment, and then the
// room that is left.
const MOMENT = 8000;
const finished = new Map();

function noteFinished() {
  for (const job of state.jobs) {
    if (job.state !== "done" || finished.has(job.id)) continue;
    finished.set(job.id, Date.now());
    setTimeout(() => changed("jobs"), MOMENT + 50);
  }
}

export const justDone = () =>
  state.jobs.findLast((job) => job.state === "done" && Date.now() - finished.get(job.id) < MOMENT);

export const onPlayer = (key, kind = "album") =>
  Object.values(state.shelf).find((entry) => entry.key === key && (entry.kind ?? "album") === kind);

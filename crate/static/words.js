// The words of the page, in the language of the moment.

let words = {};
let language = "en";

export const currentLanguage = () => language;

export async function speak(name) {
  words = await (await fetch(`/messages/${name}.json`)).json();
  language = name;
  document.documentElement.lang = name === "fr" ? "fr-CA" : "en";
}

export function t(key, values = {}) {
  return (words[key] ?? key).replace(/\{(\w+)\}/g, (_, name) => values[name] ?? "");
}

/** count("songs", 3): "3 songs". French says "0 chanson". */
export function count(stem, n, values = {}) {
  const one = new Intl.PluralRules(language).select(n) === "one";
  return t(`${stem}${one ? "_one" : "_other"}`, { n: number(n), ...values });
}

export function number(n, digits = 0) {
  return new Intl.NumberFormat(language, { maximumFractionDigits: digits }).format(n);
}

/** Bytes as Windows writes them: 53.4 GB, or 53,4 Go. */
export function size(bytes) {
  const gigabytes = bytes / 1024 ** 3;
  if (gigabytes >= 1) return t("gigabytes", { n: number(gigabytes, gigabytes < 100 ? 1 : 0) });
  const megabytes = bytes / 1024 ** 2;
  return t("megabytes", { n: number(megabytes < 1 ? Math.ceil(megabytes * 10) / 10 : megabytes, megabytes < 1 ? 1 : 0) });
}

/** 3:42 */
export function clock(seconds) {
  const whole = Math.round(seconds);
  const [hours, minutes, rest] = [Math.floor(whole / 3600), Math.floor((whole % 3600) / 60), whole % 60];
  const tail = `${hours ? String(minutes).padStart(2, "0") : minutes}:${String(rest).padStart(2, "0")}`;
  return hours ? `${hours}:${tail}` : tail;
}

/** 37 min, or 1 h 12 min */
export function duration(seconds) {
  const minutes = Math.max(1, Math.round(seconds / 60));
  if (minutes < 60) return t("minutes", { n: minutes });
  const [hours, rest] = [Math.floor(minutes / 60), minutes % 60];
  return rest ? t("hours_minutes", { h: hours, m: rest }) : t("hours", { h: hours });
}

export function timeLeft(seconds) {
  if (seconds === null || seconds === undefined) return "";
  return seconds < 50 ? t("left_soon") : t("left_minutes", { n: Math.ceil(seconds / 60) });
}

export function problem(error) {
  if (!error) return "";
  const { key, values } = error;
  if (key === "error_some_songs") return count(key, values.count, values);
  if ("bytes" in values) return t(key, { size: size(values.bytes) });
  return t(key, values);
}

const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
export const compare = (a, b) => collator.compare(a, b);

/** Letters without accents and capitals, for searching. */
export const plain = (text) => text.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();

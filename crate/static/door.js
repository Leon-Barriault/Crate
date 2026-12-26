// What is shown while there is no music yet: the first visit, a choice, a wait.

import { h } from "./dom.js";
import { device } from "./player.js";
import { attempt, state } from "./state.js";
import { problem, t } from "./words.js";

export function door(languageButton) {
  const words = h("div.words");
  const { element: drawing, screen } = device();
  screen.append(h("b.brand", {}, "Crate"));
  screen.dataset.show = "brand";
  let address = "";
  let drawn = "";

  const signIn = async () => {
    const answer = await attempt("sign-in");
    if (answer) address = answer.address;
  };
  const white = (text, onclick) => h("button.white", { type: "button", onclick }, text);
  const plain = (text, onclick) => h("button.text", { type: "button", onclick }, text);

  const views = {
    signed_out: () => [
      h("h1", {}, t("welcome")),
      h("p", {}, t("welcome_more")),
      state.status.error && h("p.trouble", {}, problem(state.status.error)),
      h("div.choices", {}, white(t("sign_in"), signIn)),
      h("small", {}, t("sign_in_note")),
    ],
    signing_in: () => [
      h("h1", {}, t("waiting_for_plex")),
      h("p", {}, t("waiting_for_plex_more")),
      h(
        "div.choices",
        {},
        h("button.white", { type: "button", onclick: signIn }, t("open_plex_again")),
        plain(t("cancel"), () => attempt("stop-signing-in")),
      ),
    ],
    choosing: () => [
      h("h1", {}, t("which_music")),
      h("p", {}, t("which_music_more")),
      h(
        "div.libraries",
        {},
        state.status.choices.map((choice) =>
          h(
            "button.library",
            { type: "button", onclick: () => attempt("choose", { server: choice.server, library: choice.library }) },
            h("b", {}, choice.title),
            h("span", {}, choice.serverName),
          ),
        ),
      ),
    ],
    connecting: () => [
      h("h1", {}, state.status.server ? t("looking_for", { name: state.status.server }) : t("looking")),
      h("p", {}, t("looking_more")),
    ],
    away: () => [
      h("h1", {}, state.status.server ? t("away", { name: state.status.server }) : t("away_unknown")),
      h("p", {}, problem(state.status.error)),
      h(
        "div.choices",
        {},
        white(t("try_now"), () => attempt("reconnect")),
        plain(t("sign_out"), () => attempt("sign-out")),
      ),
    ],
  };

  return {
    element: h("main.door", {}, h("div.corner", {}, languageButton), words, drawing),
    paint() {
      const { state: name, error, server, choices } = state.status;
      // Drawn again only when something changed, so that no button moves away
      // under the finger.
      const now = JSON.stringify([name, error, server, choices.length, document.documentElement.lang]);
      if (now === drawn) return;
      drawn = now;
      words.replaceChildren(...(views[name] ?? views.connecting)().filter(Boolean));
      if (name === "signing_in" && address) words.dataset.address = address;
    },
  };
}

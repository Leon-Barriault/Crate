// The few things that can be changed.

import { h, icon } from "./dom.js";
import { attempt, state } from "./state.js";
import { t } from "./words.js";

export function openSettings() {
  const { status, player } = state;
  const option = (value, title, detail) =>
    h(
      "label.option",
      {},
      h("input", {
        type: "radio",
        name: "format",
        value,
        checked: status.format === value,
        onchange: () => attempt("settings", { format: value }),
      }),
      h("span", {}, h("b", {}, title), h("small", {}, detail)),
    );
  const close = h("button.icon-button", { type: "button", "aria-label": t("close"), title: t("close") }, icon("close"));
  const folder = player.current ? `${player.current.letter}\\Music\\` : "Music\\";
  const libraries =
    status.choices.length > 1 &&
    h(
      "section",
      {},
      h("h3", {}, t("music_library")),
      status.choices.map((choice) =>
        h(
          "label.option",
          {},
          h("input", {
            type: "radio",
            name: "library",
            checked: choice.chosen,
            onchange: () => {
              attempt("choose", { server: choice.server, library: choice.library });
              box.close();
            },
          }),
          h("span", {}, h("b", {}, choice.title), h("small", {}, choice.serverName)),
        ),
      ),
    );
  const box = h(
    "dialog.settings",
    { "aria-label": t("settings") },
    h("header", {}, h("h2", {}, t("settings")), close),
    h(
      "section",
      {},
      h("h3", {}, t("format_title")),
      option("original", t("format_original"), t("format_original_more")),
      option("mp3-320", t("format_320"), t("format_320_more")),
      option("mp3-192", t("format_192"), t("format_192_more")),
      h("p.note", {}, t("format_note")),
    ),
    h(
      "section",
      {},
      h("h3", {}, t("lyrics_title")),
      h(
        "label.option",
        {},
        h("input", {
          type: "radio",
          name: "lyrics",
          checked: status.lyrics !== false,
          onchange: () => attempt("settings", { lyrics: true }),
        }),
        h("span", {}, h("b", {}, t("lyrics_on")), h("small", {}, t("lyrics_on_more"))),
      ),
      h(
        "label.option",
        {},
        h("input", {
          type: "radio",
          name: "lyrics",
          checked: status.lyrics === false,
          onchange: () => attempt("settings", { lyrics: false }),
        }),
        h("span", {}, h("b", {}, t("lyrics_off")), h("small", {}, t("lyrics_off_more"))),
      ),
      h("p.note", {}, t("lyrics_note")),
    ),
    libraries,
    h("section", {}, h("h3", {}, t("folder_title")), h("p.note", {}, t("folder_line", { folder }))),
    h(
      "section",
      {},
      h("h3", {}, t("account")),
      h("p.note", {}, status.person ? t("signed_in_as", { name: status.person }) : t("signed_in")),
      h(
        "button.text",
        {
          type: "button",
          onclick: async () => {
            if (await attempt("sign-out")) box.close();
          },
        },
        t("sign_out"),
      ),
    ),
    h("p.version", {}, t("version", { n: status.version })),
  );
  close.addEventListener("click", () => box.close());
  box.addEventListener("click", (event) => event.target === box && box.close());
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  box.showModal();
}

// Taking something off the player. It asks once, in its own place.

import { h, icon, write } from "./dom.js";
import { t } from "./words.js";

/** A size, and a bin that asks. remove() answers whether it worked. */
export function removal(name, remove) {
  const label = (action) => t("named", { action, title: name });
  const amount = h("em");
  const bin = h("button.icon-button", { type: "button", title: t("remove"), "aria-label": label(t("remove")) }, icon("remove"));
  const yes = h("button.text.sure", { type: "button", "aria-label": label(t("remove_sure")) }, t("remove"));
  const no = h("button.text", { type: "button", "aria-label": label(t("keep")) }, t("keep"));
  const question = h("span.held-question", { hidden: true }, yes, no);
  const element = h("span.held-tools", {}, amount, bin, question);

  const ask = asking(question, [amount, bin], no, bin);
  bin.addEventListener("click", () => ask(true));
  no.addEventListener("click", () => ask(false));
  element.addEventListener("focusout", (event) => {
    // Looking elsewhere is not a yes.
    if (!question.hidden && !yes.disabled && !element.contains(event.relatedTarget)) ask(false, false);
  });
  yes.addEventListener("click", async () => {
    const next = neighbour(element);
    yes.disabled = true;
    const done = await remove();
    yes.disabled = false;
    if (done) next?.focus({ preventScroll: true });
    else ask(false);
  });
  element.paint = (text, busy = false) => {
    write(amount, text);
    bin.disabled = busy;
  };
  return element;
}

/** Swaps a question with what is usually there.
 *
 * The focus moves first: hiding the button that has it would count as looking
 * elsewhere, and the question would be gone again.
 */
export function asking(question, usual, no, bin) {
  return (yes, focus = true) => {
    const [show, hide] = yes ? [[question], usual] : [usual, [question]];
    for (const element of show) element.hidden = false;
    if (focus) (yes ? no : bin).focus();
    for (const element of hide) element.hidden = true;
  };
}

/** The bin to go on with: the next one, else the one before. */
function neighbour(element) {
  const bins = [...document.querySelectorAll(".held-tools > .icon-button")].filter((b) => b.checkVisibility() || element.contains(b));
  const place = bins.findIndex((b) => element.contains(b));
  return bins[place + 1] ?? bins[place - 1] ?? document.querySelector("h1");
}

// Building the page. Text always goes in as text, never as code: names come
// from files that other people made.

const SVG = "http://www.w3.org/2000/svg";

/** h("a.card", { href: "#/" }, child, "text", null) */
export function h(tag, props, ...children) {
  const [name, ...classes] = tag.split(".");
  const element = document.createElement(name || "div");
  if (classes.length) element.className = classes.join(" ");
  for (const [key, value] of Object.entries(props ?? {})) {
    if (value === null || value === undefined || value === false) continue;
    if (key.startsWith("on")) element.addEventListener(key.slice(2), value);
    else if (key === "style") Object.entries(value).forEach(([n, v]) => element.style.setProperty(n, v));
    else if (key in element && typeof value !== "string") element[key] = value;
    else element.setAttribute(key, value === true ? "" : value);
  }
  element.append(...children.flat().filter((child) => child !== null && child !== undefined && child !== false));
  return element;
}

// Drawn for Crate, on a grid of 24.
const SHAPES = {
  copy: ["M12 3v10m0 0 4-4m-4 4L8 9", "M5 13v5a3 3 0 0 0 3 3h8a3 3 0 0 0 3-3v-5"],
  check: ["m5 12.5 4.5 4.5L19 7.5"],
  close: ["M6 6l12 12M18 6 6 18"],
  down: ["m6 9 6 6 6-6"],
  up: ["m6 15 6-6 6 6"],
  back: ["m15 5-7 7 7 7"],
  search: ["M4.5 11a6.5 6.5 0 1 0 13 0 6.5 6.5 0 1 0-13 0", "m16 16 4.5 4.5"],
  settings: [
    "M4 7h9.8M18.2 7H20M4 17h1.8M10.2 17H20",
    "M13.8 7a2.2 2.2 0 1 0 4.4 0 2.2 2.2 0 1 0-4.4 0M5.8 17a2.2 2.2 0 1 0 4.4 0 2.2 2.2 0 1 0-4.4 0",
  ],
  eject: ["M12 5l7 8H5z", "M5 18h14"],
  remove: ["M5 7h14M10 7V5h4v2M7 7l1 12h8l1-12"],
  again: ["M19 12a7 7 0 1 1-2.2-5.1", "M19 4v4h-4"],
  alert: ["M12 7v6M12 16.6v.2", "M3.5 12a8.5 8.5 0 1 0 17 0 8.5 8.5 0 1 0-17 0"],
  forward: ["m9 5 7 7-7 7"],
  folder: ["M3.5 7.5a2 2 0 0 1 2-2h4l2 2.5h7a2 2 0 0 1 2 2v7a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"],
  note: ["M9.5 17.5V6l9-2v11.5", "M4.5 17.5a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0M13.5 15.5a2.5 2.5 0 1 0 5 0 2.5 2.5 0 1 0-5 0"],
  record: ["M3.5 12a8.5 8.5 0 1 0 17 0 8.5 8.5 0 1 0-17 0", "M10 12a2 2 0 1 0 4 0 2 2 0 1 0-4 0"],
};

export function icon(name) {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 24 24");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("icon");
  for (const d of SHAPES[name]) {
    const path = document.createElementNS(SVG, "path");
    path.setAttribute("d", d);
    svg.append(path);
  }
  return svg;
}

/** A ring that fills. set(0.4) */
export function ring() {
  const svg = document.createElementNS(SVG, "svg");
  svg.setAttribute("viewBox", "0 0 48 48");
  svg.setAttribute("aria-hidden", "true");
  svg.classList.add("ring");
  const circles = [0, 1].map(() => {
    const circle = document.createElementNS(SVG, "circle");
    for (const [n, v] of [["cx", 24], ["cy", 24], ["r", 20], ["pathLength", 100]]) circle.setAttribute(n, v);
    svg.append(circle);
    return circle;
  });
  svg.fill = (part) => circles[1].setAttribute("stroke-dasharray", `${Math.max(part * 100, 0.01)} 100`);
  svg.fill(0);
  return svg;
}

/** Make the children match the items, and keep the elements that stay. */
export function keyed(parent, items, keyOf, create, update) {
  const wanted = new Set(items.map((item) => String(keyOf(item))));
  // Those that leave go first. Moving the others around them would take the
  // focus away from the person who is in the middle of the list.
  for (const child of [...parent.children]) if (!wanted.has(child.dataset.key)) child.remove();
  const there = new Map([...parent.children].map((child) => [child.dataset.key, child]));
  let place = parent.firstElementChild;
  for (const item of items) {
    const key = String(keyOf(item));
    let element = there.get(key);
    if (!element) {
      element = create(item);
      element.dataset.key = key;
    }
    if (element === place) place = place.nextElementSibling;
    else parent.insertBefore(element, place);
    update?.(element, item);
  }
}

/** Change a text only when it is different, so that nothing is read twice. */
export function write(element, text) {
  if (element.textContent !== text) element.textContent = text;
}

/** A cover, on a ground of its own colours until it is there. */
export function cover(path, colors, size) {
  const [a, b, c, d] = colors?.length === 4 ? colors : ["#3a3a3d", "#2c2c2f", "#28282a", "#1f1f21"];
  const frame = h("span.cover", { style: { background: `linear-gradient(135deg, ${a}, ${b} 35%, ${c} 65%, ${d})` } });
  if (!path) {
    frame.append(icon("record"));
    return frame;
  }
  const address = `/api/picture?size=${size}&path=${encodeURIComponent(path)}`;
  const picture = h("img", { src: address, alt: "", loading: "lazy", decoding: "async", draggable: false });
  picture.addEventListener("error", () => picture.replaceWith(icon("record")));
  frame.append(picture);
  return frame;
}

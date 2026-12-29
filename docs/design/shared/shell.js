/* Adds the menu, the phone bar and the shared behaviour to every app page. */
import { addCapture } from "./capture.js";

const shapes = {
  home: "M4 11l8-7 8 7v9h-5v-6H9v6H4z",
  today: "M4 6h16v14H4zM4 10h16M8 3v4M16 3v4",
  inbox: "M4 13l3-8h10l3 8v6H4zM4 13h5l1 2h4l1-2h5",
  library: "M5 4v16M10 4v16M15 5l4 15",
  spaces: "M12 4l9 5-9 5-9-5zM3 14l9 5 9-5",
  explore: "M6 6a2 2 0 100-.1M18 8a2 2 0 100-.1M10 18a2 2 0 100-.1M8 7l8 1M7 8l2 8M16 10l-5 7",
  review: "M4 4h16v16H4zM8 12l3 3 5-6",
  search: "M11 4a7 7 0 100 14 7 7 0 000-14zM20 20l-4-4",
  settings: "M4 7h9M17 7h3M15 5v4M4 17h3M11 17h9M9 15v4",
  capture: "M12 5v14M5 12h14",
  more: "M5 12h.01M12 12h.01M19 12h.01",
  menu: "M4 6h16v12H4zM9 6v12",
  details: "M4 6h16v12H4zM15 6v12",
  format: "M5 18l5-12 5 12M7 14h6M17 18v-6M15 12h4",
  back: "M14 6l-6 6 6 6",
  next: "M10 6l6 6-6 6",
  bullets: "M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01",
  numbers: "M10 6h10M10 12h10M10 18h10M4 5h1v4M4 15h2l-2 4h2",
  checks: "M4 5h6v6H4zM5.5 8l1.5 1.5L9 6.5M13 8h7M4 14h6v6H4zM13 17h7",
  centre: "M4 6h16M7 12h10M5 18h14",
  divider: "M4 12h16",
  image: "M4 5h16v14H4zM8 10a1.5 1.5 0 100-.1M4 17l5-5 4 4 3-3 4 4",
  table: "M4 5h16v14H4zM4 10h16M4 15h16M10 5v14",
  assistant: "M4 5h16v11H10l-5 4v-4H4z",
};

export const icon = (name) =>
  `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${shapes[name]}"/></svg>`;

const places = [
  { id: "home", name: "Home", key: "G H", href: "../home/home.html" },
  { id: "today", name: "Today", key: "G T", href: "../today/today.html" },
  { id: "inbox", name: "Inbox", key: "G I", href: "../inbox/inbox.html" },
  { id: "library", name: "Library", key: "G L", href: "../library/library.html" },
  { id: "spaces", name: "Spaces", key: "G S", href: "../spaces/spaces.html" },
  { id: "explore", name: "Explore", key: "G E", href: "../graph/graph.html" },
  { id: "review", name: "Review", key: "G R", href: "../ai/review.html" },
  { id: "search", name: "Search", key: "Ctrl K", href: "../search/search.html" },
  { id: "assistant", name: "Assistant", key: "G A", href: "../assistant/assistant.html" },
];
const settings = { id: "settings", name: "Settings", href: "../ai/settings.html" };
const current = document.body.dataset.place;

function link({ id, name, key, href }, extra = "") {
  const here = id === current ? 'aria-current="page"' : "";
  const hint = key ? `<kbd>${key}</kbd>` : "";
  return `<a href="${href ?? "#later"}" class="${extra}" ${here}>${icon(id)}<span>${name}</span>${hint}</a>`;
}

const byId = (id) => places.find((place) => place.id === id);

document.body.insertAdjacentHTML(
  "afterbegin",
  `<nav class="menu" id="menu" aria-label="Main">
    <span class="brand">Sonder</span>
    <button type="button" class="capture" data-capture>${icon("capture")}<span>Capture</span><kbd>C</kbd></button>
    ${places.map((place) => link(place)).join("")}
    ${link(settings, "settings")}
  </nav>`,
);

document.body.insertAdjacentHTML(
  "beforeend",
  `<nav class="phone-bar" aria-label="Main">
    ${link({ ...byId("today"), key: "" })}
    ${link({ ...byId("inbox"), key: "" })}
    <button type="button" class="capture" aria-label="Capture a thought" data-capture>${icon("capture")}</button>
    ${link({ ...byId("search"), key: "" })}
    <button type="button" data-opens="more" ${["home", "library", "spaces", "explore", "review", "assistant", "settings"].includes(current) ? 'aria-current="true"' : ""}>${icon("more")}<span>More</span></button>
  </nav>
  <div class="sheet" id="more" hidden>
    ${link({ ...byId("home"), key: "" })}
    ${link({ ...byId("library"), key: "" })}
    ${link({ ...byId("spaces"), key: "" })}
    ${link({ ...byId("explore"), key: "" })}
    ${link({ ...byId("review"), key: "" })}
    ${link({ ...byId("assistant"), key: "" })}
    ${link(settings)}
  </div>
  <p class="toast" id="toast" role="status" hidden></p>`,
);

for (const slot of document.querySelectorAll("[data-icon]")) {
  slot.insertAdjacentHTML("afterbegin", icon(slot.dataset.icon));
}

const menu = document.querySelector("#menu");
const toast = document.querySelector("#toast");
const root = document.documentElement;
root.dataset.menu ??= "side";

/** Keeps every button that opens a part in step with it. */
export function setOpen(id, open) {
  document.querySelector(`#${id}`).hidden = !open;
  for (const button of document.querySelectorAll(`[data-opens="${id}"]`)) {
    button.setAttribute("aria-expanded", String(open));
  }
}

let fading;

/** Says something short at the bottom of the page. */
export function announce(message) {
  clearTimeout(fading);
  toast.textContent = message;
  toast.hidden = false;
  fading = setTimeout(() => (toast.hidden = true), 3000);
}

function toggleMenu() {
  if (root.dataset.menu === "side") {
    root.dataset.menu = "hidden";
    menu.classList.remove("open");
  } else if (!menu.classList.toggle("open")) {
    document.querySelector(".menu-button").focus();
  }
}

document.addEventListener("click", (event) => {
  const { target } = event;
  if (target.closest('[data-later], [href="#later"]')) {
    event.preventDefault();
    announce("That screen is designed in a later task.");
  }
  if (target.closest(".menu-button")) toggleMenu();
  else if (!target.closest(".menu")) menu.classList.remove("open");
  const opener = target.closest("[data-opens]");
  if (opener) {
    const part = document.querySelector(`#${opener.dataset.opens}`);
    setOpen(part.id, part.hidden);
  }
});

document.addEventListener("keydown", (event) => {
  if (event.key === "\\" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    setOpen("details", document.querySelector("#details").hidden);
  }
  if (event.key.toLowerCase() === "k" && (event.ctrlKey || event.metaKey)) {
    event.preventDefault();
    location.href = byId("search").href;
  }
  if (event.key === "Escape") {
    menu.classList.remove("open");
    setOpen("more", false);
  }
});

addCapture({ icon, announce });

for (const part of document.querySelectorAll("[data-open]")) {
  setOpen(part.id, part.dataset.open === "wide" && innerWidth > 1000);
}

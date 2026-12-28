/* A space's blocks: showing, arranging, adding, and the space's settings. */
import { announce } from "../../shared/shell.js";

const find = (id) => document.querySelector(`#${id}`);
const [blocks, arrange, picker, settings, split, removing, separate, timeline, tabs] = [
  "blocks", "arrange", "picker", "settings", "split", "removing", "separate", "timeline", "tabs",
].map(find);

const notes = {
  Characters: ["Character", [["Maya", "Keeps the salt ledger."], ["The minister", "Signed the order in chapter three."]]],
  Places: ["Place", [["The drowned quarter", "Streets under the new reservoir."], ["Customs house", "Where the ledger is kept."]]],
  Plotlines: ["Plotline", [["The unread order", "Who knew, and when."]]],
  Themes: ["Theme", []],
  Questions: ["Question", [["Which streams run under the market?", "Open since March."]]],
  Sources: ["Source", [["The Hidden Thames", "Borrowed, due in January."], ["1920s survey map", "Ask whether it can be copied."]]],
  Claims: ["Claim", [["Cities hide the water that founded them", "Two sources so far."]]],
  "All notes": ["Note", [["A walk by the canal", "The smell of water, below the market."]]],
};

const spaces = {
  story: {
    name: "The Salt Road", about: "Story · Kept separate: its names never mix with your other notes.",
    separate: true, timeline: true, status: true, blocks: ["Characters", "Places", "Plotlines", "Themes"],
  },
  research: {
    name: "City research", about: "Research",
    separate: false, timeline: false, status: false, blocks: ["Questions", "Sources", "Claims"],
  },
  blank: { name: "Allotment year", about: "Blank", separate: false, timeline: false, status: false, blocks: [] },
};

let space;
let removed;
let arranging = false;

const offline = () => document.documentElement.dataset.state === "offline";

function list([title, rows], kind) {
  if (arranging) return "";
  const items = rows.map(([name, line]) => `<li><div class="words"><a href="#later">${name}</a><p>${line}</p></div></li>`);
  const body = rows.length ? `<ul class="rows">${items.join("")}</ul>` : `<p class="none">No ${kind.toLowerCase()} yet.</p>`;
  return `${body}<button type="button" class="tool new" data-later>+ New ${title.toLowerCase()}</button>`;
}

function controls(name, index) {
  if (!arranging) return "";
  const button = (act, words, off) =>
    `<button type="button" class="tool lined" data-act="${act}" data-index="${index}" aria-label="${words} ${name}" aria-disabled="${off}">${words}</button>`;
  return button("up", "Move up", index === 0) + button("down", "Move down", index === space.blocks.length - 1) + button("remove", "Remove", false);
}

function draw() {
  blocks.classList.toggle("arranging", arranging);
  blocks.innerHTML = space.blocks
    .map((name, index) => `<section class="block" aria-label="${name}"><header><h2>${name}</h2>${controls(name, index)}</header>${list(notes[name], name)}</section>`)
    .join("");
  find("bare").hidden = space.blocks.length > 0;
  find("crumb").textContent = find("space-name").textContent = space.name;
  find("about").textContent = space.about;
  tabs.hidden = !space.timeline;
  arrange.textContent = arranging ? "Done" : "Arrange";
  arrange.setAttribute("aria-pressed", String(arranging));
  arrange.hidden = space.blocks.length === 0;
  for (const button of [arrange, find("add-block"), find("open-settings")]) button.setAttribute("aria-disabled", String(offline()));
}

function move(from, to) {
  if (to < 0 || to >= space.blocks.length) return;
  const [name] = space.blocks.splice(from, 1);
  space.blocks.splice(to, 0, name);
  draw();
  blocks.querySelector(`[data-act="${to < from ? "up" : "down"}"][data-index="${to}"]`).focus();
  announce(`${name} is now ${to + 1} of ${space.blocks.length}`);
}

function remove(index) {
  removed = { name: space.blocks.splice(index, 1)[0], index };
  find("removed").textContent = `${removed.name} removed. Its notes stay.`;
  find("undo-line").hidden = false;
  draw();
  find("undo").focus();
}

function openPicker() {
  const left = Object.keys(notes).filter((name) => !space.blocks.includes(name));
  find("picks").innerHTML = left.map((name) => `<button value="${name}">${name}</button>`).join("");
  picker.showModal();
}

function openSettings() {
  find("rename").value = space.name;
  for (const key of ["separate", "status", "timeline"]) find(key).checked = space[key];
  settings.showModal();
}

blocks.addEventListener("click", ({ target }) => {
  const { act, index } = target.dataset;
  if (act === "up") move(Number(index), Number(index) - 1);
  if (act === "down") move(Number(index), Number(index) + 1);
  if (act === "remove") remove(Number(index));
});

arrange.addEventListener("click", () => {
  if (offline()) return;
  arranging = !arranging;
  find("undo-line").hidden = true;
  draw();
});
find("add-block").addEventListener("click", () => offline() || openPicker());
find("open-settings").addEventListener("click", () => offline() || openSettings());
find("undo").addEventListener("click", () => {
  space.blocks.splice(removed.index, 0, removed.name);
  find("undo-line").hidden = true;
  draw();
});

picker.addEventListener("close", () => {
  if (picker.returnValue) {
    space.blocks.push(picker.returnValue);
    draw();
  }
  picker.returnValue = "";
});

separate.addEventListener("change", () => {
  // Turning it on for shared notes lists them first.
  if (separate.checked && space.name === "City research") {
    separate.checked = false;
    settings.close();
    split.showModal();
  } else space.separate = separate.checked;
});
timeline.addEventListener("change", () => {
  space.timeline = timeline.checked;
  draw();
});
find("status").addEventListener("change", ({ target }) => (space.status = target.checked));
find("rename").addEventListener("change", ({ target }) => {
  space.name = target.value.trim() || space.name;
  draw();
});
split.addEventListener("close", () => {
  if (split.returnValue === "split") {
    space.separate = true;
    space.about = "Research · Kept separate: its names never mix with your other notes.";
    draw();
    announce("City research is now kept separate");
  }
  split.returnValue = "";
});
find("remove-space").addEventListener("click", () => {
  settings.close();
  removing.showModal();
});
removing.addEventListener("close", () => {
  if (removing.returnValue === "remove") location.href = "spaces.html";
});
for (const button of document.querySelectorAll("[data-cancel]")) {
  button.addEventListener("click", () => button.closest("dialog")?.close());
}

function show(state) {
  for (const dialog of [picker, settings, split, removing]) dialog.close();
  const which = { research: "research", blank: "blank", "keep-separate": "research" }[state] ?? "story";
  space = structuredClone(spaces[which]);
  arranging = state === "arrange";
  find("undo-line").hidden = true;
  draw();
  if (state === "add-block") openPicker();
  if (state === "settings") openSettings();
  if (state === "keep-separate") split.showModal();
}

document.addEventListener("statechange", ({ detail }) => show(detail));
show(document.documentElement.dataset.state);

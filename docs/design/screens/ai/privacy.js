/* What the Details panel says for each kind of note, and changing it. */
import { announce } from "../../shared/shell.js";
import { notes, stateNotes } from "./notes.js";

const find = (id) => document.querySelector(`#${id}`);
const [choose, warn, linked] = ["choose", "warn", "linked"].map(find);
const names = { cloud: "Cloud AI allowed", local: "Local AI only", none: "No AI" };
let note;
let level;

function showLevel(next, why) {
  level = next;
  find("level").textContent = names[next];
  find("why").textContent = why;
}

/** The menu marks the place this kind of note lives in. */
function markPlace(path) {
  const place = path.split(" ")[0].toLowerCase();
  for (const link of document.querySelectorAll(".menu a")) {
    const here = link.textContent.trim().toLowerCase().startsWith(place);
    if (here) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
}

function showNote(state) {
  note = stateNotes[state] ?? notes.idea;
  find("path").textContent = note.path;
  markPlace(note.path);
  find("title").textContent = note.title;
  find("first").textContent = note.first;
  find("last").textContent = note.last;
  linked.classList.remove("marked");
  showLevel(note.level, note.why);
}

function save(next) {
  const changed = next !== level;
  const leftCloud = level === "cloud";
  showLevel(next, next === note.usual ? note.why : "You chose this.");
  if (changed) announce(leftCloud ? "Saved. Jobs waiting for the cloud are cancelled." : "Saved.");
}

find("change").addEventListener("click", () => {
  choose.querySelector(`input[value="${level}"]`).checked = true;
  choose.showModal();
});

find("show").addEventListener("click", () => {
  linked.classList.add("marked");
  linked.scrollIntoView({ block: "center" });
});

document.addEventListener("click", ({ target }) => {
  if (target.closest("[data-cancel]")) target.closest("dialog").close();
});

choose.addEventListener("close", () => {
  const saved = choose.returnValue === "save";
  choose.returnValue = "";
  if (!saved) return;
  const next = choose.querySelector("input:checked").value;
  if (next !== "cloud" || level === "cloud") return save(next);
  find("warn-note").textContent = note.called;
  warn.showModal();
});

warn.addEventListener("close", () => {
  if (warn.returnValue === "allow") save("cloud");
  warn.returnValue = "";
});

document.addEventListener("statechange", ({ detail }) => showNote(detail));
showNote("note");

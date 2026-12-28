/* One question at a time: approve, reject, edit, skip and undo. */
import { announce } from "../../shared/shell.js";

const find = (selector) => document.querySelector(selector);
const questions = ["people", "match", "place"];
let waiting = [...questions];
let history = [];

const said = {
  approve: "Approved.",
  reject: "Rejected. AI will not ask this again.",
  edit: "Approved with your change.",
  skip: "Skipped. It will come back later.",
};

function draw() {
  for (const card of document.querySelectorAll("[data-card]")) {
    card.hidden = card.dataset.card !== waiting[0];
  }
  find("#left").textContent = waiting.length;
  find("#answers").hidden = !waiting.length;
  find("#nothing").hidden = waiting.length > 0;
  find("#last").hidden = !history.length;
}

function view(name) {
  for (const button of document.querySelectorAll("[data-view]")) {
    const chosen = button.dataset.view === name;
    button.setAttribute("aria-pressed", String(chosen));
    find(`#${button.dataset.view}`).hidden = !chosen;
  }
}

function answer(act) {
  if (!waiting.length) return;
  history.push({ waiting: [...waiting], act });
  const card = waiting.shift();
  if (act === "skip") waiting.push(card);
  find("#said").textContent = said[act];
  draw();
}

function undo() {
  const step = history.pop();
  if (!step) return;
  waiting = step.waiting;
  draw();
  announce("Undone.");
}

/** A place has no name to choose here, so it shares the people form. */
function edit() {
  if (!waiting.length) return;
  const dialog = find(waiting[0] === "match" ? "#edit-match" : "#edit-people");
  if (waiting[0] === "place") {
    dialog.querySelector("input").value = "Gull Point";
    dialog.querySelector("datalist").replaceChildren(new Option("Gull Point"), new Option("The Point"));
  }
  dialog.showModal();
}

const run = { approve: () => answer("approve"), reject: () => answer("reject"), skip: () => answer("skip"), edit, undo };

document.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  const { act, say } = button.dataset;
  if (act) run[act]();
  if (say) announce(say);
  if (button.dataset.view) view(button.dataset.view);
  if ("merge" in button.dataset) find("#merge-form").showModal();
});

for (const dialog of document.querySelectorAll("dialog")) {
  dialog.addEventListener("close", () => {
    if (dialog.returnValue === "save") {
      if (dialog.id === "merge-form") announce("Merged. You can split them under Decided.");
      else answer("edit");
    }
    dialog.returnValue = "";
  });
}

// The letters do nothing while you type, choose from a list or have a form open.
document.addEventListener("keydown", (event) => {
  if (event.ctrlKey || event.metaKey || event.altKey) return;
  if (event.target.closest("input, select, textarea, dialog") || find("#queue").hidden) return;
  const keys = { a: "approve", r: "reject", e: "edit", u: "undo" };
  const act = keys[event.key.toLowerCase()];
  if (!act) return;
  event.preventDefault();
  run[act]();
});

document.addEventListener("statechange", ({ detail }) => {
  const start = { match: ["match", "place"], "other-world": ["place"], empty: [] };
  waiting = [...(start[detail] ?? questions)];
  history = [];
  view(detail === "decided" ? "decided" : "queue");
  draw();
});

draw();

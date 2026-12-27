/* Sorting and deleting captured thoughts. Undo puts the last one back. */
import { announce } from "../../shared/shell.js";

const rows = document.querySelector("#rows");
const clear = document.querySelector("#clear");
const count = document.querySelector("#count");
const sorting = document.querySelector("#sorting");
const example = rows.innerHTML;
let chosen;
let last;

const waiting = () => [...rows.children];

function refresh() {
  const left = waiting().length;
  count.textContent = left === 1 ? "1 thought waiting." : `${left} thoughts waiting.`;
  count.hidden = left === 0;
  clear.hidden = left > 0;
}

function take(row, message) {
  const after = row.nextElementSibling;
  last = { row, after };
  row.remove();
  refresh();
  announce(`${message}. Press Z to undo.`);
  (after ?? rows.lastElementChild)?.querySelector(".sort").focus();
}

function undo() {
  if (!last) return;
  rows.insertBefore(last.row, last.after);
  last.row.querySelector(".sort").focus();
  last = undefined;
  refresh();
}

function sort(row) {
  chosen = row;
  const text = row.querySelector(".thought").textContent;
  sorting.querySelector("#sorted-text").textContent = text;
  sorting.querySelector("#sorted-title").value = text.split(/[.?!]/)[0];
  sorting.showModal();
}

rows.addEventListener("click", ({ target }) => {
  const row = target.closest("li");
  if (target.closest(".sort")) sort(row);
  if (target.closest(".delete")) take(row, "Deleted");
});

sorting.addEventListener("close", () => {
  if (sorting.returnValue === "sort") take(chosen, "Moved to the Library");
  sorting.returnValue = "";
});

document.addEventListener("keydown", ({ key, target, ctrlKey, metaKey }) => {
  if (ctrlKey || metaKey || target.closest("input, textarea, select, dialog")) return;
  const all = waiting();
  const here = all.findIndex((row) => row.contains(document.activeElement));
  const step = { j: 1, ArrowDown: 1, k: -1, ArrowUp: -1 }[key];
  if (step) all[Math.min(all.length - 1, Math.max(0, here + step))]?.querySelector(".sort").focus();
  if (key === "e" && here >= 0) sort(all[here]);
  if (key === "Delete" && here >= 0) take(all[here], "Deleted");
  if (key === "z") undo();
});

document.addEventListener("captured", ({ detail }) => {
  const row = document.createElement("li");
  row.innerHTML = `<div class="words"><p class="thought"></p><p class="meta">Just now</p></div>
    <button class="tool lined sort" type="button">Sort</button><button class="tool delete" type="button">Delete</button>`;
  row.querySelector(".thought").textContent = detail;
  rows.prepend(row);
  refresh();
});

document.addEventListener("statechange", ({ detail }) => {
  rows.innerHTML = detail === "empty" ? "" : example;
  rows.hidden = detail === "empty";
  refresh();
});

/* Reading an old version and restoring it as a new one. */
import { announce } from "../../shared/shell.js";

const list = document.querySelector("#versions");
const preview = document.querySelector("#preview");
const which = document.querySelector("#which");
const compare = document.querySelector("#compare");
const compareRow = document.querySelector("#compare-row");
const restore = document.querySelector("#restore");

const first = "Most cities were founded because of water, and then spent a century hiding it.";
const map = "The old survey map marks streams where there are now parking lots.";
const rivers = "Rivers get covered, renamed or turned into drains.";
const example = [
  { when: "Today, 6:52 pm", note: "Current", lines: [first, rivers, map] },
  { when: "Today, 6:31 pm", note: "This laptop", lines: [first, map] },
  { when: "Sunday, 20 December", note: "Phone", lines: [first, "Who decided to cover ours?"] },
  { when: "Friday, 4 December", note: "First version", lines: [first] },
];
let versions = [...example];
let chosen = 1;

/** Lines only in the old version are marked; lines added since are struck through. */
function paragraphs(old, now) {
  const marked = (tag, text) => {
    const line = document.createElement("p");
    const inside = document.createElement(tag);
    inside.textContent = text;
    line.append(inside);
    return line;
  };
  const kept = old.map((text) => marked(compare.checked && !now.includes(text) ? "ins" : "span", text));
  const since = compare.checked ? now.filter((text) => !old.includes(text)) : [];
  return [...kept, ...since.map((text) => marked("del", text))];
}

function draw() {
  list.replaceChildren(
    ...versions.map(({ when, note }, index) => {
      const item = document.createElement("li");
      item.innerHTML = `<button type="button" data-index="${index}"><strong></strong><span></span></button>`;
      item.querySelector("strong").textContent = when;
      item.querySelector("span").textContent = note;
      if (index === chosen) item.firstChild.setAttribute("aria-current", "true");
      return item;
    }),
  );
  const version = versions[chosen];
  preview.replaceChildren(...paragraphs(version.lines, versions[0].lines));
  which.textContent = chosen === 0 ? "This is the note as it is now." : `As it was: ${version.when}`;
  restore.hidden = chosen === 0;
  compareRow.hidden = chosen === 0;
}

list.addEventListener("click", ({ target }) => {
  const button = target.closest("button");
  if (!button) return;
  chosen = Number(button.dataset.index);
  draw();
  list.querySelector("[aria-current]").focus();
});
compare.addEventListener("change", draw);
restore.addEventListener("click", () => {
  versions = [{ when: "Just now", note: "Restored", lines: versions[chosen].lines }, ...versions.map((v, i) => (i ? v : { ...v, note: "Before restoring" }))];
  chosen = 0;
  draw();
  announce("Restored as a new version. Nothing was lost.");
});
document.addEventListener("statechange", ({ detail }) => {
  versions = detail === "single" ? [{ ...example[3], note: "Current" }] : [...example];
  chosen = detail === "single" ? 0 : 1;
  draw();
});
draw();
